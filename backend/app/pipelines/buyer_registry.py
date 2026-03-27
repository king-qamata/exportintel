from __future__ import annotations

import csv
import io
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlparse

import httpx
from sqlmodel import Session, select

from app.models import BuyerProfile, Commodity
from app.services import resolve_country


REQUIRED_COLUMNS = {
    "company_name",
    "country_code",
    "product_hs_code",
    "product_name",
    "verification_status",
    "verification_notes",
    "contact_email",
    "website",
    "minimum_order_tons",
    "last_verified_at",
}


class BuyerRegistryPipeline:
    def load_csv(self, source: str) -> list[dict[str, str]]:
        content = self._read_source(source)
        reader = csv.DictReader(io.StringIO(content))
        if reader.fieldnames is None:
            raise ValueError("Buyer registry CSV is missing a header row.")

        fieldnames = {self._normalize_header(name) for name in reader.fieldnames if name}
        missing = REQUIRED_COLUMNS - fieldnames
        if missing:
            raise ValueError(f"Buyer registry CSV is missing required columns: {', '.join(sorted(missing))}")

        rows: list[dict[str, str]] = []
        for raw_row in reader:
            normalized_row = {
                self._normalize_header(key): (value or "").strip()
                for key, value in raw_row.items()
                if key
            }
            if not normalized_row.get("company_name") or not normalized_row.get("product_hs_code"):
                continue
            rows.append(normalized_row)
        return rows

    def ingest(self, session: Session, source: str) -> int:
        rows = self.load_csv(source)
        ingested = 0

        for row in rows:
            hs_code = row["product_hs_code"]
            commodity = session.exec(select(Commodity).where(Commodity.hs_code == hs_code)).first()
            if not commodity:
                commodity = Commodity(
                    hs_code=hs_code,
                    hs_description=row["product_name"],
                    category=row.get("category") or "Imported Leads",
                )
                session.add(commodity)
                session.commit()
                session.refresh(commodity)

            _, normalized_country, _ = resolve_country(row["country_code"])
            existing = session.exec(
                select(BuyerProfile).where(
                    BuyerProfile.company_name == row["company_name"],
                    BuyerProfile.country_code == normalized_country,
                    BuyerProfile.product_hs_code == hs_code,
                )
            ).first()

            payload = {
                "company_name": row["company_name"],
                "country_code": normalized_country,
                "product_hs_code": hs_code,
                "product_name": row["product_name"],
                "verification_status": (row.get("verification_status") or "unverified").lower(),
                "verification_notes": row["verification_notes"],
                "contact_email": row["contact_email"],
                "website": row["website"],
                "minimum_order_tons": self._parse_float(row["minimum_order_tons"]),
                "last_verified_at": self._parse_date(row["last_verified_at"]),
            }

            if existing:
                for key, value in payload.items():
                    setattr(existing, key, value)
            else:
                session.add(BuyerProfile(**payload))
            ingested += 1

        session.commit()
        return ingested

    def _read_source(self, source: str) -> str:
        parsed = urlparse(source)
        if parsed.scheme in {"http", "https"}:
            with httpx.Client(timeout=60.0, follow_redirects=True) as client:
                response = client.get(source)
                response.raise_for_status()
                return response.text

        return Path(source).read_text(encoding="utf-8")

    @staticmethod
    def _normalize_header(value: str) -> str:
        return value.strip().lower().replace(" ", "_")

    @staticmethod
    def _parse_float(value: str) -> float:
        cleaned = value.replace(",", "").strip()
        return float(cleaned) if cleaned else 0.0

    @staticmethod
    def _parse_date(value: str) -> date:
        cleaned = value.strip()
        for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y/%m/%d"):
            try:
                return datetime.strptime(cleaned, fmt).date()
            except ValueError:
                continue
        raise ValueError(f"Unsupported date format: {value}")
