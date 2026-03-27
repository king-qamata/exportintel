from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from io import BytesIO
import re
from typing import Any
from zipfile import ZipFile

import httpx
from openpyxl import load_workbook
from sqlmodel import Session, select

from app.config import settings
from app.models import Commodity, TradeData


HEADER_ALIASES = {
    "hs_code": ["hs code", "hscode", "commodity code", "product code", "item code", "section code"],
    "hs_description": ["description", "commodity", "product", "item", "product description", "commodity description"],
    "partner_country": ["country", "partner country", "trading partner", "destination", "country of destination"],
    "trade_value": ["value", "trade value", "export value", "fob value", "total value", "n million", "n'million"],
    "quantity": ["quantity", "qty", "net weight", "weight"],
    "quantity_unit": ["unit", "unit of quantity", "measurement unit"],
}

COUNTRY_MAP = {
    "nigeria": "NG",
    "vietnam": "VN",
    "india": "IN",
    "germany": "DE",
    "canada": "CA",
    "netherlands": "NL",
    "mexico": "MX",
    "united states": "US",
    "united states of america": "US",
    "united arab emirates": "AE",
    "the gambia": "GM",
    "gambia": "GM",
    "ghana": "GH",
    "cameroon": "CM",
    "south korea": "KR",
    "korea": "KR",
    "korea, republic of": "KR",
    "republic of korea": "KR",
    "greece": "GR",
    "south africa": "ZA",
    "cote d'ivoire": "CI",
    "cote d’ivoire": "CI",
    "ivory coast": "CI",
    "belgium": "BE",
    "china": "CN",
    "singapore": "SG",
    "spain": "ES",
    "france": "FR",
    "italy": "IT",
    "japan": "JP",
    "brazil": "BR",
    "turkey": "TR",
    "united kingdom": "GB",
    "uk": "GB",
    "u.k.": "GB",
    "korea rep": "KR",
    "kor": "KR",
    "gha": "GH",
    "cam": "CM",
    "gre": "GR",
    "sou": "ZA",
    "the": "GM",
}


@dataclass
class NBSForeignTradePipeline:
    user_agent: str = settings.nbs_user_agent

    def fetch_file(self, source: str) -> bytes:
        if source.startswith("http://") or source.startswith("https://"):
            with httpx.Client(timeout=60.0, follow_redirects=True, headers={"User-Agent": self.user_agent}) as client:
                response = client.get(source)
                response.raise_for_status()
                return response.content

        with open(source, "rb") as file_handle:
            return file_handle.read()

    def extract_workbook_bytes(self, payload: bytes, source_name: str) -> bytes:
        if source_name.lower().endswith(".xlsx"):
            return payload

        if source_name.lower().endswith(".zip"):
            with ZipFile(BytesIO(payload)) as archive:
                for member in archive.namelist():
                    if member.lower().endswith(".xlsx"):
                        return archive.read(member)
            raise ValueError("ZIP archive does not contain an XLSX workbook.")

        # Try to detect the format
        if payload[:2] == b"PK":
            # Try to load as XLSX
            try:
                load_workbook(filename=BytesIO(payload), data_only=True)
                return payload
            except Exception:
                # Try as ZIP containing XLSX
                try:
                    with ZipFile(BytesIO(payload)) as archive:
                        for member in archive.namelist():
                            if member.lower().endswith(".xlsx"):
                                return archive.read(member)
                    raise ValueError("ZIP archive does not contain an XLSX workbook.")
                except Exception:
                    raise ValueError("Unsupported NBS file format. Expected an XLSX file or ZIP containing an XLSX.")

        raise ValueError("Unsupported NBS file format. Expected an XLSX file or ZIP containing an XLSX.")

    def parse_workbook(self, workbook_bytes: bytes, quarter: str, source_label: str = "NBS") -> list[dict[str, Any]]:
        workbook = load_workbook(filename=BytesIO(workbook_bytes), data_only=True)
        parsed_rows: list[dict[str, Any]] = []
        year, month = self._quarter_to_period(quarter)

        for sheet in workbook.worksheets:
            header_map = self._detect_header_map(sheet)
            if not header_map or "trade_value" not in header_map:
                continue

            for row in sheet.iter_rows(min_row=header_map["row_number"] + 1, values_only=True):
                hs_code = self._extract_hs_code(row, header_map)
                trade_value = self._extract_numeric(row, header_map.get("trade_value"))
                partner = self._extract_text(row, header_map.get("partner_country"))

                if not hs_code or trade_value is None or not partner:
                    continue

                parsed_rows.append(
                    {
                        "hs_code": hs_code,
                        "hs_description": self._extract_text(row, header_map.get("hs_description")) or "NBS commodity",
                        "exporter_country": "NG",
                        "importer_country": self._country_code(partner),
                        "trade_value_usd": trade_value,
                        "trade_currency": "NGN",
                        "quantity": self._extract_numeric(row, header_map.get("quantity")) or 0.0,
                        "quantity_unit": self._extract_text(row, header_map.get("quantity_unit")) or "N/A",
                        "year": year,
                        "month": month,
                        "source": source_label,
                    }
                )

        return parsed_rows

    def upsert_rows(self, session: Session, rows: list[dict[str, Any]]) -> int:
        ingested = 0

        for row in rows:
            commodity = session.exec(select(Commodity).where(Commodity.hs_code == row["hs_code"])).first()
            if not commodity:
                commodity = Commodity(
                    hs_code=row["hs_code"],
                    hs_description=row["hs_description"],
                    category="Imported from NBS",
                )
                session.add(commodity)
                session.flush()

            trade = session.exec(
                select(TradeData).where(
                    TradeData.hs_code == row["hs_code"],
                    TradeData.exporter_country == row["exporter_country"],
                    TradeData.importer_country == row["importer_country"],
                    TradeData.year == row["year"],
                    TradeData.month == row["month"],
                    TradeData.source == row["source"],
                )
            ).first()

            if trade:
                trade.trade_value_usd = row["trade_value_usd"]
                trade.trade_currency = row["trade_currency"]
                trade.quantity = row["quantity"]
                trade.quantity_unit = row["quantity_unit"]
            else:
                session.add(
                    TradeData(
                        hs_code=row["hs_code"],
                        exporter_country=row["exporter_country"],
                        importer_country=row["importer_country"],
                        trade_value_usd=row["trade_value_usd"],
                        trade_currency=row["trade_currency"],
                        quantity=row["quantity"],
                        quantity_unit=row["quantity_unit"],
                        year=row["year"],
                        month=row["month"],
                        source=row["source"],
                        created_at=datetime.utcnow(),
                    )
                )
            ingested += 1

        session.commit()
        return ingested

    def ingest(self, session: Session, source: str, quarter: str) -> int:
        payload = self.fetch_file(source)
        workbook_bytes = self.extract_workbook_bytes(payload, source)
        rows = self.parse_workbook(workbook_bytes=workbook_bytes, quarter=quarter)
        return self.upsert_rows(session, rows)

    def _detect_header_map(self, sheet: Any) -> dict[str, Any] | None:
        for index, row in enumerate(sheet.iter_rows(min_row=1, max_row=12, values_only=True), start=1):
            normalized = [self._normalize_header(value) for value in row]
            mapping: dict[str, int] = {}
            for target, aliases in HEADER_ALIASES.items():
                for column_index, cell in enumerate(normalized):
                    if cell and any(alias in cell for alias in aliases):
                        mapping[target] = column_index
                        break

            if "trade_value" in mapping and ("hs_code" in mapping or "hs_description" in mapping):
                mapping["row_number"] = index
                return mapping
        return None

    def _extract_hs_code(self, row: tuple[Any, ...], header_map: dict[str, Any]) -> str | None:
        if "hs_code" in header_map:
            value = self._extract_text(row, header_map.get("hs_code"))
            if value:
                match = re.search(r"\b\d{4,10}\b", value.replace(" ", ""))
                if match:
                    return match.group(0)

        description = self._extract_text(row, header_map.get("hs_description")) or ""
        match = re.search(r"\b\d{4,10}\b", description.replace(" ", ""))
        return match.group(0) if match else None

    def _extract_text(self, row: tuple[Any, ...], index: int | None) -> str | None:
        if index is None or index >= len(row):
            return None
        value = row[index]
        if value is None:
            return None
        text = str(value).strip()
        return text or None

    def _extract_numeric(self, row: tuple[Any, ...], index: int | None) -> float | None:
        text = self._extract_text(row, index)
        if text is None:
            return None
        cleaned = text.replace(",", "").replace("₦", "").replace("$", "")
        try:
            return float(cleaned)
        except ValueError:
            return None

    def _normalize_header(self, value: Any) -> str:
        return str(value or "").strip().lower()

    def _country_code(self, name: str) -> str:
        normalized = re.sub(r"\s+", " ", name.strip().lower())
        normalized = normalized.removeprefix("the ")
        return COUNTRY_MAP.get(normalized, normalized[:3].upper())

    def _quarter_to_period(self, quarter: str) -> tuple[int, int]:
        match = re.fullmatch(r"(\d{4})-?Q([1-4])", quarter.strip().upper())
        if not match:
            raise ValueError("Quarter must be in the form 2025Q1 or 2025-Q1.")
        year = int(match.group(1))
        q = int(match.group(2))
        return year, q * 3
