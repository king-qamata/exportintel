from sqlmodel import Session

from app.database import create_db_and_tables, engine
from app.seed import run_seed
from app.services import (
    get_compliance_requirements,
    get_commodity_insights,
    get_freight_routes,
    get_opportunities,
    get_trade_finance_offers,
    get_verified_buyers,
    search_commodities,
)


def setup_module() -> None:
    create_db_and_tables()
    run_seed()


def test_opportunities_are_ranked() -> None:
    with Session(engine) as session:
        results = get_opportunities(session, exporter="NG", limit=3)
        assert len(results) == 3
        assert results[0].demand_score >= results[1].demand_score


def test_search_returns_matches() -> None:
    with Session(engine) as session:
        results = search_commodities(session, "cashew")
        assert any(item.hs_code == "080131" for item in results)


def test_commodity_insights_exist() -> None:
    with Session(engine) as session:
        insights = get_commodity_insights(session, "080131")
        assert insights is not None
        assert insights.top_importers


def test_compliance_requirements_exist() -> None:
    with Session(engine) as session:
        response = get_compliance_requirements(session, "180100", "DE")
        assert response is not None
        assert response.requirements


def test_verified_buyers_filter() -> None:
    with Session(engine) as session:
        buyers = get_verified_buyers(session, hs_code="080131", country="VN")
        assert buyers
        assert buyers[0].country == "Vietnam"


def test_freight_routes_exist() -> None:
    with Session(engine) as session:
        plan = get_freight_routes(session, "180100", "DE")
        assert plan is not None
        assert plan.routes


def test_trade_finance_filter() -> None:
    with Session(engine) as session:
        offers = get_trade_finance_offers(session, hs_code="080131", country="VN")
        assert offers
        assert offers[0].target_country == "Vietnam"
