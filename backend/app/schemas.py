from datetime import date

from pydantic import BaseModel


class TradeOpportunity(BaseModel):
    hs_code: str
    product_name: str
    target_country: str
    demand_score: float
    avg_price: float
    market_size_usd: float
    growth_rate: float
    price_trend: str
    source: str = "USD"


class SearchResult(BaseModel):
    hs_code: str
    hs_description: str
    category: str


class ComplianceItem(BaseModel):
    requirement_type: str
    requirement_name: str
    issuing_body: str
    notes: str


class ComplianceResponse(BaseModel):
    hs_code: str
    product_name: str
    destination_country: str
    advisory: str
    requirements: list[ComplianceItem]


class PricePoint(BaseModel):
    date: date
    price: float
    market: str


class TopImporter(BaseModel):
    country: str
    country_code: str
    actionable: bool
    total_trade_value_usd: float
    avg_price_usd: float


class FreshnessItem(BaseModel):
    source: str
    trade_currency: str
    latest_period: str
    last_ingested_at: date | None


class BuyerProfileResponse(BaseModel):
    company_name: str
    country: str
    product_hs_code: str
    product_name: str
    verification_status: str
    lead_score: int
    verification_notes: str
    contact_email: str
    website: str
    minimum_order_tons: float
    last_verified_at: date


class FreightRouteResponse(BaseModel):
    hs_code: str
    destination_country: str
    origin_port: str
    destination_port: str
    carrier_name: str
    transit_days: int
    estimated_cost_usd: float
    service_level: str
    route_notes: str


class FreightPlanResponse(BaseModel):
    hs_code: str
    product_name: str
    destination_country: str
    advisory: str
    routes: list[FreightRouteResponse]


class TradeFinanceOfferResponse(BaseModel):
    lender_name: str
    product_name: str
    eligible_hs_code: str
    target_country: str
    facility_type: str
    min_amount_usd: float
    max_amount_usd: float
    indicative_rate: str
    tenor_days: int
    collateral_requirement: str
    notes: str
    contact_channel: str


class TradeRecordResponse(BaseModel):
    hs_code: str
    product_name: str
    importer_country: str
    trade_value: float
    trade_currency: str
    quantity: float
    quantity_unit: str
    year: int
    month: int
    source: str


class SyncRunResponse(BaseModel):
    source: str
    status: str
    details: str
    records_processed: int
    started_at: str
    finished_at: str | None


class UserAccountCreateRequest(BaseModel):
    full_name: str
    email: str
    company_name: str | None = None
    role: str | None = None


class UserAccountResponse(BaseModel):
    id: int
    full_name: str
    email: str
    company_name: str | None
    role: str | None
    watchlist_count: int
    created_at: str
    last_active_at: str


class WatchlistCreateRequest(BaseModel):
    watcher_email: str
    hs_code: str
    country_code: str | None = None
    source_mode: str = "usd"
    note: str = ""


class WatchlistItemResponse(BaseModel):
    id: int
    watcher_email: str
    hs_code: str
    product_name: str
    country: str
    country_code: str | None
    source_mode: str
    note: str
    created_at: str
    alert_count: int = 0


class WatchlistAlertResponse(BaseModel):
    watchlist_id: int
    hs_code: str
    product_name: str
    country: str
    country_code: str | None
    source_mode: str
    severity: str
    title: str
    message: str


class ImporterMarketSummary(BaseModel):
    hs_code: str
    product_name: str
    country: str
    country_code: str
    source_mode: str
    total_trade_value: float
    trade_currency: str
    avg_unit_price: float
    recent_periods: list[str]
    advisory: str


class CommodityInsights(BaseModel):
    hs_code: str
    product_name: str
    category: str
    source_mode: str
    price_history: list[PricePoint]
    forecast: list[float]
    top_importers: list[TopImporter]
    freshness: list[FreshnessItem]
    market_analysis: dict[str, float | str]
