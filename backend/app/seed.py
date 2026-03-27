from datetime import date

from sqlmodel import Session, delete, select

from app.database import create_db_and_tables, engine
from app.models import BuyerProfile, Commodity, ComplianceRequirement, FreightRoute, MarketPrice, TradeData, TradeFinanceOffer


COMMODITIES = [
    Commodity(hs_code="080131", hs_description="Cashew nuts in shell", category="Agriculture"),
    Commodity(hs_code="121190", hs_description="Hibiscus flowers and other plants", category="Agriculture"),
    Commodity(hs_code="180100", hs_description="Cocoa beans", category="Agriculture"),
    Commodity(hs_code="120740", hs_description="Sesame seeds", category="Agriculture"),
    Commodity(hs_code="151590", hs_description="Shea butter and other vegetable fats", category="Processed Goods"),
]


TRADE_ROWS = [
    TradeData(hs_code="080131", exporter_country="NG", importer_country="VN", trade_value_usd=1600000, trade_currency="USD", quantity=700, quantity_unit="MT", year=2024, month=6, source="seed"),
    TradeData(hs_code="080131", exporter_country="NG", importer_country="VN", trade_value_usd=1820000, trade_currency="USD", quantity=760, quantity_unit="MT", year=2025, month=6, source="seed"),
    TradeData(hs_code="080131", exporter_country="NG", importer_country="IN", trade_value_usd=1100000, trade_currency="USD", quantity=480, quantity_unit="MT", year=2024, month=6, source="seed"),
    TradeData(hs_code="080131", exporter_country="NG", importer_country="IN", trade_value_usd=1240000, trade_currency="USD", quantity=510, quantity_unit="MT", year=2025, month=6, source="seed"),
    TradeData(hs_code="121190", exporter_country="NG", importer_country="DE", trade_value_usd=620000, trade_currency="USD", quantity=130, quantity_unit="MT", year=2024, month=6, source="seed"),
    TradeData(hs_code="121190", exporter_country="NG", importer_country="DE", trade_value_usd=760000, trade_currency="USD", quantity=145, quantity_unit="MT", year=2025, month=6, source="seed"),
    TradeData(hs_code="121190", exporter_country="NG", importer_country="MX", trade_value_usd=420000, trade_currency="USD", quantity=95, quantity_unit="MT", year=2024, month=6, source="seed"),
    TradeData(hs_code="121190", exporter_country="NG", importer_country="MX", trade_value_usd=550000, trade_currency="USD", quantity=112, quantity_unit="MT", year=2025, month=6, source="seed"),
    TradeData(hs_code="180100", exporter_country="NG", importer_country="NL", trade_value_usd=2100000, trade_currency="USD", quantity=980, quantity_unit="MT", year=2024, month=6, source="seed"),
    TradeData(hs_code="180100", exporter_country="NG", importer_country="NL", trade_value_usd=2450000, trade_currency="USD", quantity=1040, quantity_unit="MT", year=2025, month=6, source="seed"),
    TradeData(hs_code="120740", exporter_country="NG", importer_country="AE", trade_value_usd=880000, trade_currency="USD", quantity=390, quantity_unit="MT", year=2024, month=6, source="seed"),
    TradeData(hs_code="120740", exporter_country="NG", importer_country="AE", trade_value_usd=970000, trade_currency="USD", quantity=415, quantity_unit="MT", year=2025, month=6, source="seed"),
    TradeData(hs_code="151590", exporter_country="NG", importer_country="CA", trade_value_usd=510000, trade_currency="USD", quantity=150, quantity_unit="MT", year=2024, month=6, source="seed"),
    TradeData(hs_code="151590", exporter_country="NG", importer_country="CA", trade_value_usd=690000, trade_currency="USD", quantity=168, quantity_unit="MT", year=2025, month=6, source="seed"),
]


PRICE_ROWS = [
    MarketPrice(hs_code="080131", price_usd=2280, market="International", location="Lagos", price_date=date(2026, 3, 1)),
    MarketPrice(hs_code="080131", price_usd=2320, market="International", location="Lagos", price_date=date(2026, 3, 5)),
    MarketPrice(hs_code="080131", price_usd=2380, market="International", location="Lagos", price_date=date(2026, 3, 10)),
    MarketPrice(hs_code="080131", price_usd=2410, market="International", location="Lagos", price_date=date(2026, 3, 15)),
    MarketPrice(hs_code="121190", price_usd=4550, market="International", location="Kano", price_date=date(2026, 3, 1)),
    MarketPrice(hs_code="121190", price_usd=4620, market="International", location="Kano", price_date=date(2026, 3, 7)),
    MarketPrice(hs_code="121190", price_usd=4680, market="International", location="Kano", price_date=date(2026, 3, 14)),
    MarketPrice(hs_code="180100", price_usd=2140, market="International", location="Ondo", price_date=date(2026, 3, 1)),
    MarketPrice(hs_code="180100", price_usd=2190, market="International", location="Ondo", price_date=date(2026, 3, 8)),
    MarketPrice(hs_code="180100", price_usd=2255, market="International", location="Ondo", price_date=date(2026, 3, 15)),
]


COMPLIANCE_ROWS = [
    ComplianceRequirement(
        hs_code="180100",
        destination_country="DE",
        requirement_type="Document",
        requirement_name="Commercial invoice and packing list",
        issuing_body="Importer / Customs",
        notes="Core shipment documents required before destination clearance.",
    ),
    ComplianceRequirement(
        hs_code="180100",
        destination_country="DE",
        requirement_type="Quality",
        requirement_name="Phytosanitary certificate",
        issuing_body="NAQS",
        notes="Plant-product exports usually need health certification before departure.",
    ),
    ComplianceRequirement(
        hs_code="180100",
        destination_country="DE",
        requirement_type="Regulatory",
        requirement_name="Destination-market due diligence review",
        issuing_body="Importer compliance team",
        notes="Check traceability, sustainability, and buyer documentation requirements before shipment.",
    ),
    ComplianceRequirement(
        hs_code="080131",
        destination_country="IN",
        requirement_type="Document",
        requirement_name="Certificate of origin",
        issuing_body="Authorised chamber / issuer",
        notes="Often requested to support trade paperwork and preferential treatment.",
    ),
    ComplianceRequirement(
        hs_code="080131",
        destination_country="IN",
        requirement_type="Inspection",
        requirement_name="Pre-shipment quality inspection",
        issuing_body="Buyer-appointed inspection agent",
        notes="Moisture, grade, and defect checks are commonly requested before loading.",
    ),
    ComplianceRequirement(
        hs_code="121190",
        destination_country="MX",
        requirement_type="Document",
        requirement_name="Phytosanitary certificate",
        issuing_body="NAQS",
        notes="Botanical exports generally require sanitary export paperwork.",
    ),
    ComplianceRequirement(
        hs_code="151590",
        destination_country="CA",
        requirement_type="Labeling",
        requirement_name="Ingredient and packaging review",
        issuing_body="Importer / destination regulator",
        notes="Claims and packaging details should be reviewed before first shipment.",
    ),
]


BUYER_ROWS = [
    BuyerProfile(
        company_name="Rotterdam Cocoa Ingredients BV",
        country_code="NL",
        product_hs_code="180100",
        product_name="Cocoa beans",
        verification_status="verified",
        verification_notes="Website and trade references reviewed, with recent buyer activity captured in internal notes.",
        contact_email="procurement@rotterdamcocoa.example",
        website="https://rotterdamcocoa.example",
        minimum_order_tons=24,
        last_verified_at=date(2026, 2, 18),
    ),
    BuyerProfile(
        company_name="Viet Cashew Processing Co.",
        country_code="VN",
        product_hs_code="080131",
        product_name="Cashew nuts in shell",
        verification_status="verified",
        verification_notes="Identity, website presence, and shipment relevance reviewed. Fresh payment checks still recommended.",
        contact_email="buying@vietcashew.example",
        website="https://vietcashew.example",
        minimum_order_tons=18,
        last_verified_at=date(2026, 3, 2),
    ),
    BuyerProfile(
        company_name="Maple Naturals Import Inc.",
        country_code="CA",
        product_hs_code="151590",
        product_name="Shea butter and other vegetable fats",
        verification_status="watchlist",
        verification_notes="Basic web presence found, but beneficial ownership and payment references still need review.",
        contact_email="sourcing@maplenaturals.example",
        website="https://maplenaturals.example",
        minimum_order_tons=8,
        last_verified_at=date(2026, 1, 29),
    ),
    BuyerProfile(
        company_name="Herbal Mexico Foods SA",
        country_code="MX",
        product_hs_code="121190",
        product_name="Hibiscus flowers and other plants",
        verification_status="verified",
        verification_notes="Product fit and buyer presence reviewed; confirm final contract and payment protections before first shipment.",
        contact_email="imports@herbalmexico.example",
        website="https://herbalmexico.example",
        minimum_order_tons=10,
        last_verified_at=date(2026, 2, 9),
    ),
]


FREIGHT_ROWS = [
    FreightRoute(
        hs_code="080131",
        destination_country="VN",
        origin_port="Lagos / Apapa",
        destination_port="Ho Chi Minh City",
        carrier_name="BlueWave Consolidators",
        transit_days=29,
        estimated_cost_usd=3450,
        service_level="standard",
        route_notes="Cheapest seeded route. Watch for congestion risk during heavy port weeks.",
    ),
    FreightRoute(
        hs_code="080131",
        destination_country="IN",
        origin_port="Tin Can Island",
        destination_port="Nhava Sheva",
        carrier_name="OceanSpan Logistics",
        transit_days=23,
        estimated_cost_usd=3180,
        service_level="standard",
        route_notes="Balanced route for cashew cargo with moderate transit time.",
    ),
    FreightRoute(
        hs_code="180100",
        destination_country="DE",
        origin_port="Lagos / Apapa",
        destination_port="Hamburg",
        carrier_name="NorthSea Cargo",
        transit_days=21,
        estimated_cost_usd=4120,
        service_level="priority",
        route_notes="Faster sailing window suited to time-sensitive buyer schedules.",
    ),
    FreightRoute(
        hs_code="151590",
        destination_country="CA",
        origin_port="Lagos / Apapa",
        destination_port="Montreal",
        carrier_name="Atlantic Trade Lines",
        transit_days=32,
        estimated_cost_usd=4360,
        service_level="temperature-aware",
        route_notes="Includes handling guidance for premium packaged shea products.",
    ),
]


TRADE_FINANCE_ROWS = [
    TradeFinanceOffer(
        lender_name="Access Trade Desk",
        product_name="Pre-shipment working capital",
        eligible_hs_code="080131",
        target_country="VN",
        facility_type="Purchase order finance",
        min_amount_usd=25000,
        max_amount_usd=200000,
        indicative_rate="2.5% monthly",
        tenor_days=90,
        collateral_requirement="Confirmed purchase order and stock evidence",
        notes="Suitable for exporters needing input purchase support before loading.",
        contact_channel="tradeclub@access.example",
    ),
    TradeFinanceOffer(
        lender_name="Sterling Export Finance",
        product_name="Invoice discounting",
        eligible_hs_code="180100",
        target_country="DE",
        facility_type="Post-shipment finance",
        min_amount_usd=40000,
        max_amount_usd=350000,
        indicative_rate="18% per annum equivalent",
        tenor_days=120,
        collateral_requirement="Accepted invoice and buyer confirmation",
        notes="Useful when shipment has moved but payment cycle is still open.",
        contact_channel="exports@sterling.example",
    ),
    TradeFinanceOffer(
        lender_name="AfriChain Trade Fund",
        product_name="Structured export advance",
        eligible_hs_code="121190",
        target_country="MX",
        facility_type="Pre- and post-shipment combo",
        min_amount_usd=15000,
        max_amount_usd=120000,
        indicative_rate="Negotiated by risk grade",
        tenor_days=75,
        collateral_requirement="Warehouse receipts or off-take agreement",
        notes="Designed for smaller agriculture exporters moving multiple short cycles.",
        contact_channel="origination@africhainfund.example",
    ),
    TradeFinanceOffer(
        lender_name="Maple Corridor Capital",
        product_name="SME export line",
        eligible_hs_code="151590",
        target_country="CA",
        facility_type="Receivables-backed line",
        min_amount_usd=10000,
        max_amount_usd=90000,
        indicative_rate="From 16% per annum equivalent",
        tenor_days=60,
        collateral_requirement="Buyer history and receivables assignment",
        notes="Fits repeat shea and natural-product orders with shorter payment cycles.",
        contact_channel="exports@maplecorridor.example",
    ),
]


def run_seed(reset_existing: bool = True) -> None:
    create_db_and_tables()
    with Session(engine) as session:
        if reset_existing:
            session.exec(delete(TradeFinanceOffer))
            session.exec(delete(FreightRoute))
            session.exec(delete(BuyerProfile))
            session.exec(delete(ComplianceRequirement))
            session.exec(delete(MarketPrice))
            session.exec(delete(TradeData))
            session.exec(delete(Commodity))
            session.commit()
        else:
            existing = session.exec(select(Commodity)).first()
            if existing:
                print("Seed skipped because the database already contains commodity data.")
                return

        session.add_all(COMMODITIES)
        session.commit()

        session.add_all(TRADE_ROWS)
        session.add_all(PRICE_ROWS)
        session.add_all(COMPLIANCE_ROWS)
        session.add_all(BUYER_ROWS)
        session.add_all(FREIGHT_ROWS)
        session.add_all(TRADE_FINANCE_ROWS)
        session.commit()

        total_commodities = len(session.exec(select(Commodity)).all())
        total_trades = len(session.exec(select(TradeData)).all())
        total_requirements = len(session.exec(select(ComplianceRequirement)).all())
        total_buyers = len(session.exec(select(BuyerProfile)).all())
        total_routes = len(session.exec(select(FreightRoute)).all())
        total_finance = len(session.exec(select(TradeFinanceOffer)).all())
        print(
            f"Seeded {total_commodities} commodities, {total_trades} trade records, "
            f"{total_requirements} compliance requirements, {total_buyers} buyer profiles, "
            f"{total_routes} freight routes, and {total_finance} trade finance offers."
        )


if __name__ == "__main__":
    run_seed()
