from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime
from io import StringIO
import json
from pathlib import Path
from typing import Any

import httpx
from sqlmodel import Session, select

from app.config import settings
from app.models import Commodity, TradeData


ALPHA3_TO_ALPHA2 = {
    "NGA": "NG",
    "VNM": "VN",
    "IND": "IN",
    "DEU": "DE",
    "CAN": "CA",
    "NLD": "NL",
    "MEX": "MX",
    "USA": "US",
    "ARE": "AE",
}


@dataclass
class UNComtradePipeline:
    base_url: str = settings.un_comtrade_base_url
    api_key: str | None = settings.un_comtrade_api_key
    subscription_key: str | None = settings.un_comtrade_subscription_key

    def fetch_trade_data(self, reporter: str, period: str, commodity_code: str | None, frequency: str = "A") -> dict[str, Any]:
        package_error: Exception | None = None
        try:
            return self._fetch_with_official_package(
                reporter=reporter,
                period=period,
                commodity_code=commodity_code,
                frequency=frequency,
            )
        except Exception as exc:
            package_error = exc

        headers = {"Cache-Control": "no-cache"}
        if self.api_key:
            headers["Ocp-Apim-Subscription-Key"] = self.api_key

        request_variants = [
            (
                self.base_url,
                self._drop_none({
                    "type": "C",
                    "freq": frequency,
                    "px": "HS",
                    "reporter": reporter,
                    "partner": "0",
                    "flow": "2",
                    "cmdCode": commodity_code,
                    "ps": period,
                    "format": "json",
                }),
            ),
            (
                "https://comtradeplus.un.org/",
                self._drop_none({
                    "type": "C",
                    "freq": frequency,
                    "px": "HS",
                    "ps": period,
                    "r": reporter,
                    "p": "0",
                    "rg": "2",
                    "cc": commodity_code,
                    "fmt": "json",
                    "max": "50000",
                }),
            ),
            (
                "https://comtradeplus.un.org/",
                self._drop_none({
                    "type": "C",
                    "freq": frequency,
                    "px": "HS",
                    "ps": period,
                    "r": reporter,
                    "p": "0",
                    "rg": "2",
                    "cc": commodity_code,
                    "fmt": "csv",
                    "max": "50000",
                }),
            ),
        ]

        last_error: ValueError | Exception | None = package_error
        with httpx.Client(timeout=30.0, follow_redirects=True) as client:
            for url, params in request_variants:
                response = client.get(url, params=params, headers=headers)
                response.raise_for_status()
                content_type = response.headers.get("content-type", "")
                body = response.text.strip()

                if not body:
                    last_error = ValueError("UN Comtrade returned an empty response body.")
                    continue

                try:
                    return self._parse_response(body=body, content_type=content_type)
                except ValueError as exc:
                    last_error = exc
                    continue

        if last_error:
            raise last_error
        raise ValueError("UN Comtrade request failed without a usable response.")

    def _fetch_with_official_package(self, reporter: str, period: str, commodity_code: str | None, frequency: str) -> dict[str, Any]:
        try:
            import comtradeapicall
        except ImportError as exc:
            raise ValueError("Official UN Comtrade Python package is not installed in the backend environment.") from exc

        kwargs = {
            "typeCode": "C",
            "freqCode": frequency,
            "clCode": "HS",
            "period": period,
            "reporterCode": reporter,
            "cmdCode": commodity_code,
            "flowCode": "X",
            "partnerCode": None,
            "partner2Code": None,
            "customsCode": None,
            "motCode": None,
            "maxRecords": 2500 if self.subscription_key else 500,
            "format_output": "JSON",
            "aggregateBy": None,
            "breakdownMode": "classic",
            "countOnly": None,
            "includeDesc": True,
        }

        if self.subscription_key:
            dataframe = comtradeapicall.getFinalData(self.subscription_key, **kwargs)
        else:
            dataframe = comtradeapicall.previewFinalData(**kwargs)

        if dataframe is None:
            raise ValueError("Official UN Comtrade package returned no data frame.")

        records = dataframe.to_dict(orient="records")
        if records:
            preview_keys = ", ".join(sorted(str(key) for key in records[0].keys()))
            print(f"UN Comtrade package returned {len(records)} raw rows. Sample columns: {preview_keys}")
        else:
            print("UN Comtrade package returned 0 raw rows.")
        return {"dataset": records}

    def load_trade_data_from_source(self, source: str) -> dict[str, Any]:
        if source.startswith("http://") or source.startswith("https://"):
            with httpx.Client(timeout=60.0, follow_redirects=True) as client:
                response = client.get(source)
                response.raise_for_status()
                body = response.text.strip()
                content_type = response.headers.get("content-type", "")
                if not body:
                    raise ValueError("UN Comtrade source download returned an empty response body.")
                return self._parse_response(body=body, content_type=content_type)

        path = Path(source)
        if not path.exists():
            raise ValueError(f"UN Comtrade source file was not found: {source}")

        body = path.read_text(encoding="utf-8")
        if not body.strip():
            raise ValueError(f"UN Comtrade source file is empty: {source}")

        suffix = path.suffix.lower()
        content_type = "application/json" if suffix == ".json" else "text/csv" if suffix == ".csv" else "text/plain"
        return self._parse_response(body=body, content_type=content_type)

    def normalize(self, payload: dict[str, Any]) -> list[dict[str, Any]]:
        rows = payload.get("data") or payload.get("dataset") or []
        normalized: list[dict[str, Any]] = []

        for row in rows:
            hs_code = str(
                row.get("cmdCode")
                or row.get("commodityCode")
                or row.get("cmd code")
                or row.get("cmdCodeFull")
                or row.get("Commodity Code")
                or row.get("classificationCode")
                or row.get("cmd_code")
                or ""
            ).strip()
            if not hs_code:
                continue

            quantity = self._to_float(
                row.get("qty")
                or row.get("netWgt")
                or row.get("NetWeight")
                or row.get("Net Weight")
                or row.get("Qty")
                or row.get("Trade Quantity")
                or row.get("quantity")
                or 0
            )
            quantity_unit = (
                row.get("qtyUnitAbbr")
                or row.get("qtyUnitCode")
                or row.get("qtDesc")
                or row.get("qtyUnit")
                or row.get("Qty Unit")
                or row.get("Trade Quantity Unit")
                or row.get("quantityUnit")
                or "N/A"
            )
            period_value = str(
                row.get("period")
                or row.get("refYear")
                or row.get("yr")
                or row.get("Period")
                or row.get("RefYear")
                or row.get("Year")
                or ""
            ).strip()
            year, month = self._split_period(period_value)

            trade_value = self._to_float(
                row.get("primaryValue")
                or row.get("TradeValue")
                or row.get("tradeValue")
                or row.get("fobvalue")
                or row.get("FOB Value")
                or row.get("Trade Value (US$)")
                or 0
            )

            normalized.append(
                {
                    "hs_code": hs_code,
                    "hs_description": (
                        row.get("cmdDesc")
                        or row.get("commodityDesc")
                        or row.get("cmdDescE")
                        or row.get("Commodity")
                        or row.get("Commodity Description")
                        or row.get("cmd description")
                        or "Unknown commodity"
                    ),
                    "exporter_country": self._country_code(
                        row.get("reporterISO")
                        or row.get("reporterCode")
                        or row.get("rt3ISO")
                        or row.get("rtCode")
                        or row.get("Reporter")
                        or row.get("Reporter ISO")
                        or row.get("Reporter ISO")
                    ),
                    "importer_country": self._country_code(
                        row.get("partnerISO")
                        or row.get("partnerCode")
                        or row.get("pt3ISO")
                        or row.get("ptCode")
                        or row.get("Partner")
                        or row.get("Partner ISO")
                        or row.get("Partner ISO")
                    ),
                    "trade_value_usd": trade_value,
                    "trade_currency": "USD",
                    "quantity": quantity,
                    "quantity_unit": str(quantity_unit),
                    "year": year,
                    "month": month,
                    "source": "UNComtrade",
                }
            )

        print(f"UN Comtrade normalization produced {len(normalized)} rows from {len(rows)} raw rows.")
        return normalized

    def upsert_rows(self, session: Session, rows: list[dict[str, Any]]) -> int:
        ingested = 0

        for row in rows:
            commodity = session.exec(select(Commodity).where(Commodity.hs_code == row["hs_code"])).first()
            if not commodity:
                commodity = Commodity(
                    hs_code=row["hs_code"],
                    hs_description=row["hs_description"],
                    category="Imported from UN Comtrade",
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

    def ingest(self, session: Session, reporter: str, periods: list[str], commodity_codes: list[str | None], frequency: str = "A") -> int:
        total = 0
        for period in periods:
            for commodity_code in commodity_codes:
                payload = self.fetch_trade_data(reporter=reporter, period=period, commodity_code=commodity_code, frequency=frequency)
                rows = self.normalize(payload)
                if not rows and frequency == "A" and self._is_year(period):
                    monthly_periods = self._monthly_periods_for_year(period)
                    print(
                        f"No annual UN Comtrade rows returned for {commodity_code or 'ALL'} in {period}. "
                        f"Trying monthly fallback for {', '.join(monthly_periods)}."
                    )
                    for monthly_period in monthly_periods:
                        monthly_payload = self.fetch_trade_data(
                            reporter=reporter,
                            period=monthly_period,
                            commodity_code=commodity_code,
                            frequency="M",
                        )
                        monthly_rows = self.normalize(monthly_payload)
                        total += self.upsert_rows(session, monthly_rows)
                    continue
                total += self.upsert_rows(session, rows)
        return total

    def ingest_from_source(self, session: Session, source: str) -> int:
        payload = self.load_trade_data_from_source(source)
        rows = self.normalize(payload)
        return self.upsert_rows(session, rows)

    def _country_code(self, value: Any) -> str:
        text = str(value or "").strip().upper()
        if len(text) == 2:
            return text
        if len(text) == 3 and text.isalpha():
            return ALPHA3_TO_ALPHA2.get(text, text)
        return text[:3] if text else "UNK"

    def _split_period(self, value: str) -> tuple[int, int]:
        if not value:
            return 0, 0
        if len(value) == 6 and value.isdigit():
            return int(value[:4]), int(value[4:])
        if len(value) == 4 and value.isdigit():
            return int(value), 0
        return 0, 0

    def _to_float(self, value: Any) -> float:
        try:
            return float(value)
        except (TypeError, ValueError):
            return 0.0

    def _is_year(self, value: str) -> bool:
        return len(value) == 4 and value.isdigit()

    def _monthly_periods_for_year(self, year: str) -> list[str]:
        return [f"{year}{month:02d}" for month in range(1, 13)]

    def _parse_response(self, body: str, content_type: str) -> dict[str, Any]:
        lowered = content_type.lower()

        if "json" in lowered:
            try:
                return json.loads(body)
            except json.JSONDecodeError as exc:
                preview = body[:240].replace("\n", " ")
                raise ValueError(f"UN Comtrade JSON parsing failed. Body preview: {preview}") from exc

        if "csv" in lowered or self._looks_like_csv(body):
            reader = csv.DictReader(StringIO(body))
            return {"dataset": list(reader)}

        try:
            return json.loads(body)
        except json.JSONDecodeError as exc:
            preview = body[:240].replace("\n", " ")
            raise ValueError(
                f"UN Comtrade returned a non-JSON/non-CSV response with content type '{content_type}'. "
                f"Body preview: {preview}"
            ) from exc

    def _looks_like_csv(self, body: str) -> bool:
        first_line = body.splitlines()[0] if body.splitlines() else ""
        return "," in first_line and "doctype html" not in first_line.lower()

    def _drop_none(self, payload: dict[str, Any]) -> dict[str, Any]:
        return {key: value for key, value in payload.items() if value is not None}
