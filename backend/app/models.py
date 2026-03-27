from datetime import date, datetime
from typing import Optional

from sqlalchemy import UniqueConstraint
from sqlmodel import Field, SQLModel


class Commodity(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    hs_code: str = Field(index=True, unique=True, max_length=10)
    hs_description: str
    category: str
    created_at: datetime = Field(default_factory=datetime.utcnow)


class TradeData(SQLModel, table=True):
    __table_args__ = (
        UniqueConstraint(
            "hs_code",
            "exporter_country",
            "importer_country",
            "year",
            "month",
            "source",
            name="uq_trade_data_observation",
        ),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    hs_code: str = Field(index=True, foreign_key="commodity.hs_code", max_length=10)
    exporter_country: str = Field(index=True, max_length=3)
    importer_country: str = Field(index=True, max_length=3)
    trade_value_usd: float
    trade_currency: str = Field(default="USD", max_length=3)
    quantity: float
    quantity_unit: str = Field(max_length=20)
    year: int = Field(index=True)
    month: int = Field(index=True)
    source: str = Field(max_length=50)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class MarketPrice(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    hs_code: str = Field(index=True, foreign_key="commodity.hs_code", max_length=10)
    price_usd: float
    market: str = Field(max_length=100)
    location: str = Field(max_length=100)
    price_date: date = Field(index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ComplianceRequirement(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    hs_code: str = Field(index=True, foreign_key="commodity.hs_code", max_length=10)
    destination_country: str = Field(index=True, max_length=3)
    requirement_type: str = Field(max_length=100)
    requirement_name: str
    issuing_body: str
    notes: str
    source: str = Field(default="seed", max_length=50)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class BuyerProfile(SQLModel, table=True):
    __table_args__ = (
        UniqueConstraint(
            "company_name",
            "country_code",
            "product_hs_code",
            name="uq_buyer_profile_company_country_product",
        ),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    company_name: str
    country_code: str = Field(index=True, max_length=3)
    product_hs_code: str = Field(index=True, foreign_key="commodity.hs_code", max_length=10)
    product_name: str
    verification_status: str = Field(max_length=50)
    verification_notes: str
    contact_email: str
    website: str
    minimum_order_tons: float
    last_verified_at: date
    created_at: datetime = Field(default_factory=datetime.utcnow)


class FreightRoute(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    hs_code: str = Field(index=True, foreign_key="commodity.hs_code", max_length=10)
    destination_country: str = Field(index=True, max_length=3)
    origin_port: str
    destination_port: str
    carrier_name: str
    transit_days: int
    estimated_cost_usd: float
    service_level: str = Field(max_length=50)
    route_notes: str
    source: str = Field(default="seed", max_length=50)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class TradeFinanceOffer(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    lender_name: str
    product_name: str
    eligible_hs_code: str = Field(index=True, foreign_key="commodity.hs_code", max_length=10)
    target_country: str = Field(index=True, max_length=3)
    facility_type: str = Field(max_length=100)
    min_amount_usd: float
    max_amount_usd: float
    indicative_rate: str
    tenor_days: int
    collateral_requirement: str
    notes: str
    contact_channel: str
    source: str = Field(default="seed", max_length=50)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class SyncRun(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    source: str = Field(index=True, max_length=50)
    status: str = Field(max_length=20)
    details: str
    records_processed: int = 0
    started_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    finished_at: datetime | None = None


class UserAccount(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    full_name: str
    email: str = Field(index=True, unique=True)
    company_name: str | None = None
    role: str | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    last_active_at: datetime = Field(default_factory=datetime.utcnow, index=True)


class WatchlistItem(SQLModel, table=True):
    __table_args__ = (
        UniqueConstraint(
            "watcher_email",
            "hs_code",
            "country_code",
            "source_mode",
            name="uq_watchlist_subscription",
        ),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    watcher_email: str = Field(index=True)
    hs_code: str = Field(index=True, foreign_key="commodity.hs_code", max_length=10)
    country_code: str | None = Field(default=None, index=True, max_length=3)
    source_mode: str = Field(default="usd", max_length=10)
    note: str = Field(default="")
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)
