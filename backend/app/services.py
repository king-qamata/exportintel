from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime
from math import isfinite
from statistics import mean

from sqlmodel import Session, select

from app.models import BuyerProfile, Commodity, ComplianceRequirement, FreightRoute, MarketPrice, SyncRun, TradeData, TradeFinanceOffer, UserAccount, WatchlistItem
from app.schemas import (
    BuyerProfileResponse,
    CommodityInsights,
    ComplianceItem,
    ComplianceResponse,
    FreshnessItem,
    FreightPlanResponse,
    FreightRouteResponse,
    ImporterMarketSummary,
    PricePoint,
    SearchResult,
    SyncRunResponse,
    TradeRecordResponse,
    TradeFinanceOfferResponse,
    TopImporter,
    TradeOpportunity,
    UserAccountCreateRequest,
    UserAccountResponse,
    WatchlistAlertResponse,
    WatchlistCreateRequest,
    WatchlistItemResponse,
)


COUNTRY_NAMES = {
    "NG": "Nigeria",
    "VN": "Vietnam",
    "IN": "India",
    "DE": "Germany",
    "CA": "Canada",
    "NL": "Netherlands",
    "MX": "Mexico",
    "US": "United States",
    "AE": "United Arab Emirates",
    "GM": "The Gambia",
    "GH": "Ghana",
    "CM": "Cameroon",
    "KR": "South Korea",
    "GR": "Greece",
    "ZA": "South Africa",
    "CI": "Cote d'Ivoire",
    "BE": "Belgium",
    "CN": "China",
    "SG": "Singapore",
    "ES": "Spain",
    "FR": "France",
    "IT": "Italy",
    "JP": "Japan",
    "BR": "Brazil",
    "TR": "Turkey",
    "GB": "United Kingdom",
    "KOR": "South Korea",
    "GRE": "Greece",
    "SOU": "South Africa",
    "CAM": "Cameroon",
    "GHA": "Ghana",
    "THE": "The Gambia",
    "MY": "Malaysia",
    "MYS": "Malaysia",
    "BE": "Belgium",
    "BEL": "Belgium",
    "WORLD": "World",
    "W00": "World",
    "WLD": "World",
    "_X": "Unspecified",
    "UNS": "Unspecified",
}

ACTIONABLE_COUNTRY_CODES = {
    "NG", "VN", "IN", "DE", "CA", "NL", "MX", "US", "AE", "GM", "GH", "CM", "KR", "GR",
    "ZA", "CI", "BE", "CN", "SG", "ES", "FR", "IT", "JP", "BR", "TR", "GB", "MY",
}

ALPHA3_TO_ALPHA2 = {
    "KOR": "KR",
    "GRE": "GR",
    "CAM": "CM",
    "GHA": "GH",
    "MYS": "MY",
    "BEL": "BE",
    "THE": "GM",
}

ALPHA2_TO_ALIASES = {
    "KR": {"KR", "KOR"},
    "GR": {"GR", "GRE"},
    "CM": {"CM", "CAM"},
    "GH": {"GH", "GHA"},
    "MY": {"MY", "MYS"},
    "BE": {"BE", "BEL"},
    "GM": {"GM", "THE"},
}


def search_commodities(session: Session, query: str) -> list[SearchResult]:
    statement = select(Commodity).where(
        (Commodity.hs_description.ilike(f"%{query}%")) | (Commodity.hs_code.ilike(f"%{query}%"))
    )
    commodities = session.exec(statement).all()
    return [
        SearchResult(hs_code=item.hs_code, hs_description=item.hs_description, category=item.category)
        for item in commodities[:20]
    ]


def resolve_country(raw_code: str) -> tuple[str, str, bool]:
    code = (raw_code or "").strip().upper()
    normalized_code = ALPHA3_TO_ALPHA2.get(code, code)
    label = COUNTRY_NAMES.get(code) or COUNTRY_NAMES.get(normalized_code) or raw_code
    actionable = normalized_code in ACTIONABLE_COUNTRY_CODES
    return label, normalized_code, actionable


def country_aliases(raw_code: str) -> set[str]:
    _, normalized_code, _ = resolve_country(raw_code)
    aliases = {raw_code.upper(), normalized_code}
    aliases.update(ALPHA2_TO_ALIASES.get(normalized_code, set()))
    return {item for item in aliases if item}


def build_lead_score(verification_status: str, last_verified_at, minimum_order_tons: float) -> int:
    status_score = {"verified": 70, "watchlist": 35, "unverified": 20}.get(verification_status, 10)
    recency_days = max((date.today() - last_verified_at).days, 0)
    recency_score = 20 if recency_days <= 30 else 12 if recency_days <= 90 else 5
    size_score = 10 if minimum_order_tons <= 25 else 6
    return status_score + recency_score + size_score


def finite_number(value: float | int | None) -> float | None:
    if value is None:
        return None
    number = float(value)
    return number if isfinite(number) else None


def build_user_account_response(session: Session, account: UserAccount) -> UserAccountResponse:
    watchlist_count = len(
        session.exec(select(WatchlistItem).where(WatchlistItem.watcher_email == account.email)).all()
    )
    return UserAccountResponse(
        id=account.id or 0,
        full_name=account.full_name,
        email=account.email,
        company_name=account.company_name,
        role=account.role,
        watchlist_count=watchlist_count,
        created_at=account.created_at.isoformat(),
        last_active_at=account.last_active_at.isoformat(),
    )


def create_or_update_user_account(session: Session, payload: UserAccountCreateRequest) -> UserAccountResponse:
    normalized_email = payload.email.lower().strip()
    account = session.exec(select(UserAccount).where(UserAccount.email == normalized_email)).first()
    if account:
        account.full_name = payload.full_name.strip()
        account.company_name = payload.company_name.strip() if payload.company_name else None
        account.role = payload.role.strip() if payload.role else None
        account.last_active_at = datetime.utcnow()
    else:
        account = UserAccount(
            full_name=payload.full_name.strip(),
            email=normalized_email,
            company_name=payload.company_name.strip() if payload.company_name else None,
            role=payload.role.strip() if payload.role else None,
        )
        session.add(account)
    session.commit()
    session.refresh(account)
    return build_user_account_response(session, account)


def get_user_account(session: Session, email: str) -> UserAccountResponse | None:
    normalized_email = email.lower().strip()
    account = session.exec(select(UserAccount).where(UserAccount.email == normalized_email)).first()
    if not account:
        return None
    account.last_active_at = datetime.utcnow()
    session.add(account)
    session.commit()
    session.refresh(account)
    return build_user_account_response(session, account)


def get_freshness(session: Session, hs_code: str | None = None) -> list[FreshnessItem]:
    statement = select(TradeData)
    if hs_code:
        statement = statement.where(TradeData.hs_code == hs_code)

    trades = session.exec(statement).all()
    grouped: dict[tuple[str, str], list[TradeData]] = defaultdict(list)
    for trade in trades:
        grouped[(trade.source, trade.trade_currency)].append(trade)

    freshness: list[FreshnessItem] = []
    for (source, currency), rows in grouped.items():
        latest = max(rows, key=lambda item: (item.year, item.month, item.created_at))
        latest_period = f"{latest.year}-{str(latest.month).zfill(2)}" if latest.month else str(latest.year)
        freshness.append(
            FreshnessItem(
                source=source,
                trade_currency=currency,
                latest_period=latest_period,
                last_ingested_at=latest.created_at.date() if latest.created_at else None,
            )
        )

    freshness.sort(key=lambda item: (item.last_ingested_at or date.min, item.latest_period), reverse=True)
    return freshness


def get_compliance_requirements(session: Session, hs_code: str, destination_country: str) -> ComplianceResponse | None:
    commodity = session.exec(select(Commodity).where(Commodity.hs_code == hs_code)).first()
    if not commodity:
        return None

    country_code = destination_country.upper()
    requirements = session.exec(
        select(ComplianceRequirement).where(
            ComplianceRequirement.hs_code == hs_code,
            ComplianceRequirement.destination_country == country_code,
        )
    ).all()

    return ComplianceResponse(
        hs_code=hs_code,
        product_name=commodity.hs_description,
        destination_country=COUNTRY_NAMES.get(country_code, country_code),
        advisory=(
            "This MVP compliance view is guidance only. Confirm live destination-market rules, "
            "customs requirements, and buyer-specific paperwork before shipment."
        ),
        requirements=[
            ComplianceItem(
                requirement_type=item.requirement_type,
                requirement_name=item.requirement_name,
                issuing_body=item.issuing_body,
                notes=item.notes,
            )
            for item in requirements
        ],
    )


def get_verified_buyers(
    session: Session,
    hs_code: str | None = None,
    country: str | None = None,
    limit: int = 20,
) -> list[BuyerProfileResponse]:
    statement = select(BuyerProfile)
    if hs_code:
        statement = statement.where(BuyerProfile.product_hs_code == hs_code)
    if country:
        statement = statement.where(BuyerProfile.country_code.in_(country_aliases(country)))

    buyers = session.exec(statement).all()
    buyers.sort(key=lambda item: (-build_lead_score(item.verification_status, item.last_verified_at, item.minimum_order_tons), item.company_name))

    return [
        BuyerProfileResponse(
            company_name=item.company_name,
            country=COUNTRY_NAMES.get(item.country_code, item.country_code),
            product_hs_code=item.product_hs_code,
            product_name=item.product_name,
            verification_status=item.verification_status,
            lead_score=build_lead_score(item.verification_status, item.last_verified_at, item.minimum_order_tons),
            verification_notes=item.verification_notes,
            contact_email=item.contact_email,
            website=item.website,
            minimum_order_tons=item.minimum_order_tons,
            last_verified_at=item.last_verified_at,
        )
        for item in buyers[:limit]
    ]


def get_freight_routes(session: Session, hs_code: str, destination_country: str) -> FreightPlanResponse | None:
    commodity = session.exec(select(Commodity).where(Commodity.hs_code == hs_code)).first()
    if not commodity:
        return None

    country_code = destination_country.upper()
    routes = session.exec(
        select(FreightRoute).where(
            FreightRoute.hs_code == hs_code,
            FreightRoute.destination_country.in_(country_aliases(country_code)),
        )
    ).all()
    routes.sort(key=lambda item: (item.estimated_cost_usd, item.transit_days))

    return FreightPlanResponse(
        hs_code=hs_code,
        product_name=commodity.hs_description,
        destination_country=COUNTRY_NAMES.get(country_code, country_code),
        advisory=(
            "Freight estimates are seed-backed planning guidance. Confirm sailing schedules, "
            "container availability, insurance, and current port charges before booking."
        ),
        routes=[
            FreightRouteResponse(
                hs_code=item.hs_code,
                destination_country=COUNTRY_NAMES.get(item.destination_country, item.destination_country),
                origin_port=item.origin_port,
                destination_port=item.destination_port,
                carrier_name=item.carrier_name,
                transit_days=item.transit_days,
                estimated_cost_usd=item.estimated_cost_usd,
                service_level=item.service_level,
                route_notes=item.route_notes,
            )
            for item in routes
        ],
    )


def get_trade_finance_offers(
    session: Session,
    hs_code: str | None = None,
    country: str | None = None,
    limit: int = 20,
) -> list[TradeFinanceOfferResponse]:
    statement = select(TradeFinanceOffer)
    if hs_code:
        statement = statement.where(TradeFinanceOffer.eligible_hs_code == hs_code)
    if country:
        statement = statement.where(TradeFinanceOffer.target_country.in_(country_aliases(country)))

    offers = session.exec(statement).all()
    offers.sort(key=lambda item: (item.min_amount_usd, item.lender_name))

    return [
        TradeFinanceOfferResponse(
            lender_name=item.lender_name,
            product_name=item.product_name,
            eligible_hs_code=item.eligible_hs_code,
            target_country=COUNTRY_NAMES.get(item.target_country, item.target_country),
            facility_type=item.facility_type,
            min_amount_usd=item.min_amount_usd,
            max_amount_usd=item.max_amount_usd,
            indicative_rate=item.indicative_rate,
            tenor_days=item.tenor_days,
            collateral_requirement=item.collateral_requirement,
            notes=item.notes,
            contact_channel=item.contact_channel,
        )
        for item in offers[:limit]
    ]


def get_opportunities(
    session: Session,
    exporter: str = "NG",
    sector: str | None = None,
    limit: int = 10,
    source_mode: str = "usd",
    year: int | None = None,
    month: int | None = None,
) -> list[TradeOpportunity]:
    statement = select(TradeData).where(TradeData.exporter_country == exporter)
    if source_mode == "usd":
        statement = statement.where(TradeData.trade_currency == "USD")
    elif source_mode == "nbs":
        statement = statement.where(TradeData.source == "NBS")
    if year is not None:
        statement = statement.where(TradeData.year == year)
    if month is not None:
        statement = statement.where(TradeData.month == month)

    trades = session.exec(statement).all()
    commodities = {item.hs_code: item for item in session.exec(select(Commodity)).all()}

    grouped: dict[tuple[str, str], list[TradeData]] = defaultdict(list)
    for trade in trades:
        commodity = commodities.get(trade.hs_code)
        if not commodity:
            continue
        if sector and commodity.category.lower() != sector.lower():
            continue
        if source_mode == "usd" and not resolve_country(trade.importer_country)[2]:
            continue
        grouped[(trade.hs_code, trade.importer_country)].append(trade)

    opportunities: list[TradeOpportunity] = []
    for (hs_code, importer_country), rows in grouped.items():
        prices = []
        for row in rows:
            trade_value = finite_number(row.trade_value_usd)
            quantity = finite_number(row.quantity)
            if trade_value is None or quantity in (None, 0):
                continue
            unit_price = trade_value / quantity
            if isfinite(unit_price):
                prices.append(unit_price)
        if source_mode == "usd" and not prices:
            continue

        values_by_year: dict[int, float] = defaultdict(float)
        for row in rows:
            trade_value = finite_number(row.trade_value_usd)
            if trade_value is None:
                continue
            values_by_year[row.year] += trade_value

        if not values_by_year:
            continue

        sorted_years = sorted(values_by_year)
        latest_value = values_by_year[sorted_years[-1]]
        previous_value = values_by_year[sorted_years[-2]] if len(sorted_years) > 1 else latest_value
        growth_rate = 0.0 if previous_value == 0 else ((latest_value - previous_value) / previous_value) * 100
        avg_price = mean(prices) if prices else 0.0
        demand_score = round((latest_value / 100000) + (growth_rate * 0.6) + (len(rows) * 1.5), 2)
        if not all(isfinite(value) for value in (latest_value, previous_value, growth_rate, avg_price, demand_score)):
            continue
        price_trend = "up" if growth_rate > 5 else "down" if growth_rate < -5 else "stable"
        commodity = commodities[hs_code]

        label, _, _ = resolve_country(importer_country)
        opportunities.append(
            TradeOpportunity(
                hs_code=hs_code,
                product_name=commodity.hs_description,
                target_country=label,
                demand_score=demand_score,
                avg_price=round(avg_price, 2),
                market_size_usd=round(latest_value, 2),
                growth_rate=round(growth_rate, 2),
                price_trend=price_trend,
                source="NBS" if source_mode == "nbs" else "USD",
            )
        )

    opportunities.sort(key=lambda item: item.demand_score, reverse=True)
    return opportunities[:limit]


def get_trade_records(
    session: Session,
    exporter: str = "NG",
    source: str | None = None,
    hs_code: str | None = None,
    limit: int = 50,
) -> list[TradeRecordResponse]:
    statement = select(TradeData).where(TradeData.exporter_country == exporter)
    if source:
        statement = statement.where(TradeData.source == source)
    if hs_code:
        statement = statement.where(TradeData.hs_code == hs_code)

    trades = session.exec(statement).all()
    commodities = {item.hs_code: item for item in session.exec(select(Commodity)).all()}
    trades.sort(key=lambda item: (item.year, item.month, item.trade_value_usd), reverse=True)

    return [
        TradeRecordResponse(
            hs_code=item.hs_code,
            product_name=commodities.get(item.hs_code).hs_description if commodities.get(item.hs_code) else item.hs_code,
            importer_country=resolve_country(item.importer_country)[0],
            trade_value=item.trade_value_usd,
            trade_currency=item.trade_currency,
            quantity=item.quantity,
            quantity_unit=item.quantity_unit,
            year=item.year,
            month=item.month,
            source=item.source,
        )
        for item in trades[:limit]
    ]


def get_sync_runs(session: Session, limit: int = 10) -> list[SyncRunResponse]:
    runs = session.exec(select(SyncRun)).all()
    runs.sort(key=lambda item: item.started_at, reverse=True)
    return [
        SyncRunResponse(
            source=item.source,
            status=item.status,
            details=item.details,
            records_processed=item.records_processed,
            started_at=item.started_at.isoformat(),
            finished_at=item.finished_at.isoformat() if item.finished_at else None,
        )
        for item in runs[:limit]
    ]


def create_watchlist_item(session: Session, payload: WatchlistCreateRequest) -> WatchlistItemResponse | None:
    commodity = session.exec(select(Commodity).where(Commodity.hs_code == payload.hs_code)).first()
    if not commodity:
        return None

    normalized_country = None
    country_label = "All active markets"
    if payload.country_code:
        country_label, normalized_country, _ = resolve_country(payload.country_code)

    source_mode = "nbs" if payload.source_mode.lower() == "nbs" else "usd"
    existing = session.exec(
        select(WatchlistItem).where(
            WatchlistItem.watcher_email == payload.watcher_email.lower().strip(),
            WatchlistItem.hs_code == payload.hs_code,
            WatchlistItem.country_code == normalized_country,
            WatchlistItem.source_mode == source_mode,
        )
    ).first()
    if existing:
        return build_watchlist_response(session, existing)

    item = WatchlistItem(
        watcher_email=payload.watcher_email.lower().strip(),
        hs_code=payload.hs_code,
        country_code=normalized_country,
        source_mode=source_mode,
        note=payload.note.strip(),
    )
    session.add(item)
    session.commit()
    session.refresh(item)
    return WatchlistItemResponse(
        id=item.id,
        watcher_email=item.watcher_email,
        hs_code=item.hs_code,
        product_name=commodity.hs_description,
        country=country_label,
        country_code=normalized_country,
        source_mode=item.source_mode,
        note=item.note,
        created_at=item.created_at.isoformat(),
        alert_count=0,
    )


def delete_watchlist_item(session: Session, watchlist_id: int, watcher_email: str) -> bool:
    item = session.exec(
        select(WatchlistItem).where(
            WatchlistItem.id == watchlist_id,
            WatchlistItem.watcher_email == watcher_email.lower().strip(),
        )
    ).first()
    if not item:
        return False

    session.delete(item)
    session.commit()
    return True


def build_watchlist_response(session: Session, item: WatchlistItem) -> WatchlistItemResponse:
    commodity = session.exec(select(Commodity).where(Commodity.hs_code == item.hs_code)).first()
    country = COUNTRY_NAMES.get(item.country_code or "", item.country_code or "All active markets")
    alert_count = len(build_watchlist_alerts_for_item(session, item, commodity))
    return WatchlistItemResponse(
        id=item.id or 0,
        watcher_email=item.watcher_email,
        hs_code=item.hs_code,
        product_name=commodity.hs_description if commodity else item.hs_code,
        country=country,
        country_code=item.country_code,
        source_mode=item.source_mode,
        note=item.note,
        created_at=item.created_at.isoformat(),
        alert_count=alert_count,
    )


def get_watchlist_items(session: Session, watcher_email: str) -> list[WatchlistItemResponse]:
    items = session.exec(
        select(WatchlistItem).where(WatchlistItem.watcher_email == watcher_email.lower().strip())
    ).all()
    items.sort(key=lambda item: item.created_at, reverse=True)
    return [build_watchlist_response(session, item) for item in items]


def build_watchlist_alerts_for_item(
    session: Session,
    item: WatchlistItem,
    commodity: Commodity | None = None,
) -> list[WatchlistAlertResponse]:
    commodity = commodity or session.exec(select(Commodity).where(Commodity.hs_code == item.hs_code)).first()
    if not commodity:
        return []

    country = COUNTRY_NAMES.get(item.country_code or "", item.country_code or "All active markets")
    alerts: list[WatchlistAlertResponse] = []
    freshness = get_freshness(session=session, hs_code=item.hs_code)
    relevant_freshness = [
        row for row in freshness
        if (item.source_mode == "usd" and row.trade_currency == "USD")
        or (item.source_mode == "nbs" and row.source == "NBS")
    ]

    if relevant_freshness:
        latest = relevant_freshness[0]
        alerts.append(
            WatchlistAlertResponse(
                watchlist_id=item.id or 0,
                hs_code=item.hs_code,
                product_name=commodity.hs_description,
                country=country,
                country_code=item.country_code,
                source_mode=item.source_mode,
                severity="info",
                title="Fresh data available",
                message=(
                    f"{latest.source} shows a latest period of {latest.latest_period} for this commodity"
                    f"{f' into {country}' if item.country_code else ''}."
                ),
            )
        )
    else:
        alerts.append(
            WatchlistAlertResponse(
                watchlist_id=item.id or 0,
                hs_code=item.hs_code,
                product_name=commodity.hs_description,
                country=country,
                country_code=item.country_code,
                source_mode=item.source_mode,
                severity="warn",
                title="No matching data yet",
                message="This watchlist does not yet have a matching source slice in the current database.",
            )
        )

    if item.country_code:
        market = get_importer_market_summary(session, item.hs_code, item.country_code, item.source_mode)
        if market:
            alerts.append(
                WatchlistAlertResponse(
                    watchlist_id=item.id or 0,
                    hs_code=item.hs_code,
                    product_name=commodity.hs_description,
                    country=country,
                    country_code=item.country_code,
                    source_mode=item.source_mode,
                    severity="high" if market.total_trade_value > 1000000 else "info",
                    title="Market activity detected",
                    message=(
                        f"{country} shows {market.trade_currency} {market.total_trade_value:,.0f} "
                        f"in tracked trade value for HS {item.hs_code}."
                    ),
                )
            )

        buyers = get_verified_buyers(session, hs_code=item.hs_code, country=item.country_code, limit=3)
        if buyers:
            best = buyers[0]
            alerts.append(
                WatchlistAlertResponse(
                    watchlist_id=item.id or 0,
                    hs_code=item.hs_code,
                    product_name=commodity.hs_description,
                    country=country,
                    country_code=item.country_code,
                    source_mode=item.source_mode,
                    severity="info",
                    title="Buyer lane available",
                    message=(
                        f"{len(buyers)} example buyer lead(s) found for this corridor. "
                        f"Top scored lead: {best.company_name}."
                    ),
                )
            )
    else:
        opportunities = get_opportunities(session, exporter="NG", limit=50, source_mode=item.source_mode)
        ranked = [row for row in opportunities if row.hs_code == item.hs_code]
        if ranked:
            top = ranked[0]
            alerts.append(
                WatchlistAlertResponse(
                    watchlist_id=item.id or 0,
                    hs_code=item.hs_code,
                    product_name=commodity.hs_description,
                    country=country,
                    country_code=item.country_code,
                    source_mode=item.source_mode,
                    severity="high" if top.demand_score >= 20 else "info",
                    title="Commodity is surfacing in rankings",
                    message=(
                        f"{commodity.hs_description} is currently surfacing for {top.target_country} "
                        f"with demand score {top.demand_score}."
                    ),
                )
            )

    return alerts


def get_watchlist_alerts(session: Session, watcher_email: str) -> list[WatchlistAlertResponse]:
    items = session.exec(
        select(WatchlistItem).where(WatchlistItem.watcher_email == watcher_email.lower().strip())
    ).all()
    items.sort(key=lambda item: item.created_at, reverse=True)
    alerts: list[WatchlistAlertResponse] = []
    for item in items:
        alerts.extend(build_watchlist_alerts_for_item(session, item))
    return alerts


def get_commodity_insights(session: Session, hs_code: str) -> CommodityInsights | None:
    return get_commodity_insights_for_source(session=session, hs_code=hs_code, source_mode="usd")


def get_commodity_insights_for_source(session: Session, hs_code: str, source_mode: str = "usd") -> CommodityInsights | None:
    commodity = session.exec(select(Commodity).where(Commodity.hs_code == hs_code)).first()
    if not commodity:
        return None

    prices = session.exec(select(MarketPrice).where(MarketPrice.hs_code == hs_code).order_by(MarketPrice.price_date)).all()
    statement = select(TradeData).where(
        TradeData.hs_code == hs_code,
        TradeData.exporter_country == "NG",
    )
    if source_mode == "usd":
        statement = statement.where(TradeData.trade_currency == "USD")
    elif source_mode == "nbs":
        statement = statement.where(TradeData.source == "NBS")
    trades = session.exec(statement).all()

    price_history = [
        PricePoint(date=item.price_date, price=round(price_value, 2), market=item.market)
        for item in prices
        if (price_value := finite_number(item.price_usd)) is not None
    ] if source_mode == "usd" else []
    recent_prices = [item.price for item in price_history[-3:]]
    baseline = recent_prices[-1] if recent_prices else 0
    forecast = [
        round(baseline * factor, 2)
        for factor in (1.01, 1.015, 1.02, 1.018, 1.022, 1.028, 1.03)
    ] if baseline else []

    importer_groups: dict[str, list[TradeData]] = defaultdict(list)
    for trade in trades:
        importer_groups[trade.importer_country].append(trade)

    top_importers: list[TopImporter] = []
    for country, rows in importer_groups.items():
        label, normalized_code, actionable = resolve_country(country)
        if source_mode == "usd" and not actionable:
            continue
        total_value = 0.0
        unit_prices = []
        for row in rows:
            trade_value = finite_number(row.trade_value_usd)
            quantity = finite_number(row.quantity)
            if trade_value is not None:
                total_value += trade_value
            if trade_value is None or quantity in (None, 0):
                continue
            unit_price = trade_value / quantity
            if isfinite(unit_price):
                unit_prices.append(unit_price)
        if not isfinite(total_value):
            continue
        top_importers.append(
            TopImporter(
                country=label,
                country_code=normalized_code,
                actionable=actionable,
                total_trade_value_usd=round(total_value, 2),
                avg_price_usd=round(mean(unit_prices), 2) if unit_prices else 0,
            )
        )

    top_importers.sort(key=lambda item: item.total_trade_value_usd, reverse=True)

    volatility = 0.0
    if len(price_history) > 1:
        price_values = [item.price for item in price_history if isfinite(item.price)]
        avg_price = mean(price_values)
        volatility = round((max(price_values) - min(price_values)) / avg_price * 100, 2) if price_values and avg_price else 0.0

    market_analysis = {
        "volatility_percent": volatility,
        "seasonality_signal": "harvest-linked",
        "price_direction": "up" if forecast and forecast[-1] > baseline else "stable",
        "buyer_concentration": "medium" if len(top_importers) >= 3 else "high",
        "trade_currency_scope": "USD-only analytics until FX normalization is added" if source_mode == "usd" else "NBS bulletin mode shows NGN-denominated trade records",
    }

    return CommodityInsights(
        hs_code=commodity.hs_code,
        product_name=commodity.hs_description,
        category=commodity.category,
        source_mode=source_mode,
        price_history=price_history,
        forecast=forecast,
        top_importers=top_importers[:5],
        freshness=get_freshness(session=session, hs_code=hs_code),
        market_analysis=market_analysis,
    )


def get_importer_market_summary(
    session: Session,
    hs_code: str,
    country_code: str,
    source_mode: str = "usd",
) -> ImporterMarketSummary | None:
    commodity = session.exec(select(Commodity).where(Commodity.hs_code == hs_code)).first()
    if not commodity:
        return None

    _, normalized_code, _ = resolve_country(country_code)
    statement = select(TradeData).where(
        TradeData.hs_code == hs_code,
        TradeData.exporter_country == "NG",
        TradeData.importer_country.in_(country_aliases(country_code)),
    )
    if source_mode == "usd":
        statement = statement.where(TradeData.trade_currency == "USD")
    elif source_mode == "nbs":
        statement = statement.where(TradeData.source == "NBS")

    trades = session.exec(statement).all()
    if not trades:
        return None

    label, normalized_code, _ = resolve_country(country_code)
    total_trade_value = 0.0
    unit_prices = []
    for item in trades:
        trade_value = finite_number(item.trade_value_usd)
        quantity = finite_number(item.quantity)
        if trade_value is not None:
            total_trade_value += trade_value
        if trade_value is None or quantity in (None, 0):
            continue
        unit_price = trade_value / quantity
        if isfinite(unit_price):
            unit_prices.append(unit_price)
    if not isfinite(total_trade_value):
        return None
    periods = sorted({f"{item.year}-{str(item.month).zfill(2)}" if item.month else str(item.year) for item in trades}, reverse=True)
    currency = trades[0].trade_currency

    return ImporterMarketSummary(
        hs_code=hs_code,
        product_name=commodity.hs_description,
        country=label,
        country_code=normalized_code,
        source_mode=source_mode,
        total_trade_value=round(total_trade_value, 2),
        trade_currency=currency,
        avg_unit_price=round(mean(unit_prices), 2) if unit_prices else 0,
        recent_periods=periods[:6],
        advisory=(
            "Use this country summary as a routing point into buyers, compliance, and freight. "
            "Confirm live buyer demand and destination rules before quoting."
        ),
    )
