from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from sqlmodel import Session

from app.config import settings
from app.database import create_db_and_tables, get_session
from app.schemas import (
    BuyerProfileResponse,
    CommodityInsights,
    ComplianceResponse,
    FreightPlanResponse,
    ImporterMarketSummary,
    SearchResult,
    SyncRunResponse,
    TradeRecordResponse,
    TradeFinanceOfferResponse,
    TradeOpportunity,
    UserAccountCreateRequest,
    UserAccountResponse,
    WatchlistAlertResponse,
    WatchlistCreateRequest,
    WatchlistItemResponse,
)
from app.services import (
    create_or_update_user_account,
    create_watchlist_item,
    delete_watchlist_item,
    get_commodity_insights,
    get_commodity_insights_for_source,
    get_compliance_requirements,
    get_freight_routes,
    get_importer_market_summary,
    get_opportunities,
    get_sync_runs,
    get_trade_records,
    get_trade_finance_offers,
    get_user_account,
    get_verified_buyers,
    get_watchlist_alerts,
    get_watchlist_items,
    search_commodities,
)


tags_metadata = [
    {
        "name": "Platform",
        "description": "Health and platform-level endpoints.",
    },
    {
        "name": "Opportunities",
        "description": "Market opportunity discovery for Nigerian exporters.",
    },
    {
        "name": "Commodities",
        "description": "Commodity search and commodity-specific market insights.",
    },
    {
        "name": "Compliance",
        "description": "Compliance guidance and buyer verification workflows for exporters.",
    },
    {
        "name": "Operations",
        "description": "Freight planning and trade finance matching workflows.",
    },
    {
        "name": "Watchlists",
        "description": "Saved commodity-market watchlists and simple alert feeds.",
    },
    {
        "name": "Accounts",
        "description": "Lightweight user profiles used to anchor watchlists in the MVP.",
    },
]

app = FastAPI(
    title=settings.app_name,
    summary="Export intelligence API for African SMB exporters",
    description=(
        "ExportIntel helps Nigerian exporters discover active buyer markets, compare prices, "
        "and inspect commodity-level demand signals.\n\n"
        "Interactive API documentation is available in Swagger UI at `/docs` and ReDoc at `/redoc`."
    ),
    version="0.1.0",
    contact={
        "name": "ExportIntel",
        "url": "https://example.com",
        "email": "support@example.com",
    },
    license_info={
        "name": "Proprietary MVP",
    },
    openapi_tags=tags_metadata,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    create_db_and_tables()


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    return RedirectResponse(url="/docs")


@app.get("/api/v1/health", tags=["Platform"], summary="Health check")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get(
    "/api/v1/opportunities",
    response_model=list[TradeOpportunity],
    tags=["Opportunities"],
    summary="List top export opportunities",
    description=(
        "Returns ranked market opportunities for a given exporter. "
        "The MVP score combines recent trade value, growth rate, and transaction activity."
    ),
)
def opportunities(
    exporter: str = Query(default="NG", min_length=2, max_length=3, description="ISO country code for the exporter, for example NG."),
    sector: str | None = Query(default=None, description="Optional commodity category filter, for example Agriculture."),
    source: str = Query(default="usd", pattern="^(usd|nbs)$", description="Choose `usd` for USD analytics or `nbs` for NBS-only bulletin data."),
    year: int | None = Query(default=None, ge=2000, le=2100, description="Optional year filter, for example 2024."),
    month: int | None = Query(default=None, ge=1, le=12, description="Optional month filter from 1 to 12."),
    limit: int = Query(default=10, ge=1, le=50, description="Maximum number of ranked opportunities to return."),
    session: Session = Depends(get_session),
) -> list[TradeOpportunity]:
    return get_opportunities(
        session=session,
        exporter=exporter.upper(),
        sector=sector,
        limit=limit,
        source_mode=source.lower(),
        year=year,
        month=month,
    )


@app.get(
    "/api/v1/search",
    response_model=list[SearchResult],
    tags=["Commodities"],
    summary="Search commodities",
    description="Search commodities by HS code or product description.",
)
def search(
    q: str = Query(..., min_length=2, description="Search term such as cashew, hibiscus, or 080131."),
    session: Session = Depends(get_session),
) -> list[SearchResult]:
    return search_commodities(session=session, query=q)


@app.get(
    "/api/v1/commodity/{hs_code}/insights",
    response_model=CommodityInsights,
    tags=["Commodities"],
    summary="Get commodity insights",
    description=(
        "Returns recent market prices, a simple short-term forecast, top importers, "
        "and basic market signals for a commodity."
    ),
)
def commodity_insights(hs_code: str, session: Session = Depends(get_session)) -> CommodityInsights:
    insights = get_commodity_insights(session=session, hs_code=hs_code)
    if not insights:
        raise HTTPException(status_code=404, detail="Commodity not found")
    return insights


@app.get(
    "/api/v1/commodity/{hs_code}/insights/source",
    response_model=CommodityInsights,
    tags=["Commodities"],
    summary="Get commodity insights by source",
    description="Returns commodity insights for a selected source mode such as USD analytics or NBS bulletin data.",
)
def commodity_insights_by_source(
    hs_code: str,
    source: str = Query(default="usd", pattern="^(usd|nbs)$", description="Choose `usd` or `nbs`."),
    session: Session = Depends(get_session),
) -> CommodityInsights:
    insights = get_commodity_insights_for_source(session=session, hs_code=hs_code, source_mode=source.lower())
    if not insights:
        raise HTTPException(status_code=404, detail="Commodity not found")
    return insights


@app.get(
    "/api/v1/commodity/{hs_code}/market/{country_code}",
    response_model=ImporterMarketSummary,
    tags=["Commodities"],
    summary="Get importer market summary",
    description="Returns a drilldown summary for one importer market and commodity combination.",
)
def importer_market_summary(
    hs_code: str,
    country_code: str,
    source: str = Query(default="usd", pattern="^(usd|nbs)$", description="Choose `usd` or `nbs`."),
    session: Session = Depends(get_session),
) -> ImporterMarketSummary:
    summary = get_importer_market_summary(session=session, hs_code=hs_code, country_code=country_code, source_mode=source.lower())
    if not summary:
        raise HTTPException(status_code=404, detail="Importer market summary not found")
    return summary


@app.get(
    "/api/v1/compliance",
    response_model=ComplianceResponse,
    tags=["Compliance"],
    summary="Get compliance guidance",
    description="Returns seed-backed compliance guidance for a product and destination country.",
)
def compliance(
    hs_code: str = Query(..., min_length=4, description="Product HS code, for example 180100."),
    destination: str = Query(..., min_length=2, max_length=3, description="Destination ISO country code, for example DE."),
    session: Session = Depends(get_session),
) -> ComplianceResponse:
    response = get_compliance_requirements(session=session, hs_code=hs_code, destination_country=destination)
    if not response:
        raise HTTPException(status_code=404, detail="Commodity not found")
    return response


@app.get(
    "/api/v1/buyers",
    response_model=list[BuyerProfileResponse],
    tags=["Compliance"],
    summary="List verified buyers",
    description="Returns seed-backed buyer verification records filtered by product or destination.",
)
def buyers(
    hs_code: str | None = Query(default=None, min_length=4, description="Optional HS code filter."),
    country: str | None = Query(default=None, min_length=2, max_length=3, description="Optional buyer country ISO code filter."),
    limit: int = Query(default=20, ge=1, le=50, description="Maximum number of buyers to return."),
    session: Session = Depends(get_session),
) -> list[BuyerProfileResponse]:
    return get_verified_buyers(session=session, hs_code=hs_code, country=country, limit=limit)


@app.get(
    "/api/v1/freight",
    response_model=FreightPlanResponse,
    tags=["Operations"],
    summary="Get freight plan options",
    description="Returns seeded route planning options for a product and destination country.",
)
def freight(
    hs_code: str = Query(..., min_length=4, description="Product HS code, for example 180100."),
    destination: str = Query(..., min_length=2, max_length=3, description="Destination ISO country code, for example DE."),
    session: Session = Depends(get_session),
) -> FreightPlanResponse:
    response = get_freight_routes(session=session, hs_code=hs_code, destination_country=destination)
    if not response:
        raise HTTPException(status_code=404, detail="Commodity not found")
    return response


@app.get(
    "/api/v1/trade-finance",
    response_model=list[TradeFinanceOfferResponse],
    tags=["Operations"],
    summary="List trade finance offers",
    description="Returns seeded trade finance offers filtered by product or destination.",
)
def trade_finance(
    hs_code: str | None = Query(default=None, min_length=4, description="Optional HS code filter."),
    country: str | None = Query(default=None, min_length=2, max_length=3, description="Optional destination country ISO code filter."),
    limit: int = Query(default=20, ge=1, le=50, description="Maximum number of offers to return."),
    session: Session = Depends(get_session),
) -> list[TradeFinanceOfferResponse]:
    return get_trade_finance_offers(session=session, hs_code=hs_code, country=country, limit=limit)


@app.get(
    "/api/v1/account",
    response_model=UserAccountResponse,
    tags=["Accounts"],
    summary="Get an account profile",
    description="Returns a lightweight account profile by email.",
)
def account(
    email: str = Query(..., min_length=5, description="Email identifier for the account."),
    session: Session = Depends(get_session),
) -> UserAccountResponse:
    account_response = get_user_account(session=session, email=email)
    if not account_response:
        raise HTTPException(status_code=404, detail="Account not found")
    return account_response


@app.post(
    "/api/v1/account",
    response_model=UserAccountResponse,
    tags=["Accounts"],
    summary="Create or update an account profile",
    description="Creates or updates a lightweight user profile for watchlists.",
)
def upsert_account(
    payload: UserAccountCreateRequest,
    session: Session = Depends(get_session),
) -> UserAccountResponse:
    return create_or_update_user_account(session=session, payload=payload)


@app.get(
    "/api/v1/watchlists",
    response_model=list[WatchlistItemResponse],
    tags=["Watchlists"],
    summary="List saved watchlists",
    description="Returns saved commodity-market watchlists for a supplied watcher email.",
)
def watchlists(
    email: str = Query(..., min_length=5, description="Email identifier used to retrieve saved watchlists."),
    session: Session = Depends(get_session),
) -> list[WatchlistItemResponse]:
    return get_watchlist_items(session=session, watcher_email=email)


@app.post(
    "/api/v1/watchlists",
    response_model=WatchlistItemResponse,
    tags=["Watchlists"],
    summary="Create a watchlist",
    description="Saves a commodity watchlist item keyed by watcher email.",
)
def create_watchlist(
    payload: WatchlistCreateRequest,
    session: Session = Depends(get_session),
) -> WatchlistItemResponse:
    item = create_watchlist_item(session=session, payload=payload)
    if not item:
        raise HTTPException(status_code=404, detail="Commodity not found")
    return item


@app.delete(
    "/api/v1/watchlists/{watchlist_id}",
    tags=["Watchlists"],
    summary="Delete a watchlist",
    description="Deletes a saved watchlist for the supplied watcher email.",
)
def remove_watchlist(
    watchlist_id: int,
    email: str = Query(..., min_length=5, description="Watcher email that owns the watchlist."),
    session: Session = Depends(get_session),
) -> dict[str, bool]:
    deleted = delete_watchlist_item(session=session, watchlist_id=watchlist_id, watcher_email=email)
    if not deleted:
        raise HTTPException(status_code=404, detail="Watchlist not found")
    return {"deleted": True}


@app.get(
    "/api/v1/alerts",
    response_model=list[WatchlistAlertResponse],
    tags=["Watchlists"],
    summary="List watchlist alerts",
    description="Returns simple alert summaries for a supplied watcher email.",
)
def alerts(
    email: str = Query(..., min_length=5, description="Email identifier used to retrieve alerts."),
    session: Session = Depends(get_session),
) -> list[WatchlistAlertResponse]:
    return get_watchlist_alerts(session=session, watcher_email=email)


@app.get(
    "/api/v1/trade-records",
    response_model=list[TradeRecordResponse],
    tags=["Operations"],
    summary="List trade records",
    description="Returns raw trade records for a chosen source such as NBS.",
)
def trade_records(
    exporter: str = Query(default="NG", min_length=2, max_length=3, description="Exporter ISO country code."),
    source: str | None = Query(default=None, description="Optional source filter, for example NBS or UNComtrade."),
    hs_code: str | None = Query(default=None, min_length=4, description="Optional HS code filter."),
    limit: int = Query(default=50, ge=1, le=200, description="Maximum number of records to return."),
    session: Session = Depends(get_session),
) -> list[TradeRecordResponse]:
    return get_trade_records(session=session, exporter=exporter.upper(), source=source, hs_code=hs_code, limit=limit)


@app.get(
    "/api/v1/sync-runs",
    response_model=list[SyncRunResponse],
    tags=["Platform"],
    summary="List recent sync runs",
    description="Returns recent ingestion/sync runs for NBS and UN Comtrade.",
)
def sync_runs(
    limit: int = Query(default=10, ge=1, le=50, description="Maximum number of sync runs to return."),
    session: Session = Depends(get_session),
) -> list[SyncRunResponse]:
    return get_sync_runs(session=session, limit=limit)
