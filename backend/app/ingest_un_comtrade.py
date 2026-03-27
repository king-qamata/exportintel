import argparse

from sqlmodel import Session

from app.database import create_db_and_tables, engine
from app.pipelines.un_comtrade import UNComtradePipeline
from app.sync import finish_sync_run, start_sync_run


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Ingest live trade data from UN Comtrade into ExportIntel.")
    parser.add_argument(
        "--source",
        help="Optional path or URL to a downloaded UN Comtrade JSON or CSV export. If provided, direct API fetching is skipped.",
    )
    parser.add_argument("--reporter", default="566", help="UN Comtrade reporter code. Nigeria is 566.")
    parser.add_argument(
        "--period",
        action="append",
        dest="periods",
        help="Reporting period, for example 2024. Repeat the flag to ingest multiple periods.",
    )
    parser.add_argument(
        "--commodity",
        action="append",
        dest="commodity_codes",
        help="HS commodity code, for example 080131. Repeat the flag to ingest multiple commodities.",
    )
    parser.add_argument(
        "--all-commodities",
        action="store_true",
        help="Ingest all commodities available for the selected reporter and period. This can be much slower and larger.",
    )
    parser.add_argument(
        "--frequency",
        default="A",
        choices=["A", "M"],
        help="A for annual data, M for monthly data.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if not args.source and (not args.periods or (not args.commodity_codes and not args.all_commodities)):
        raise SystemExit("Direct API ingestion requires at least one --period and one --commodity.")

    create_db_and_tables()
    pipeline = UNComtradePipeline()
    if args.all_commodities and not pipeline.subscription_key:
        print(
            "Warning: --all-commodities without UN_COMTRADE_SUBSCRIPTION_KEY may be truncated by preview record limits."
        )

    with Session(engine) as session:
        details = f"reporter={args.reporter}; periods={args.periods}; source_file={args.source or 'direct'}"
        run = start_sync_run(session, "UNComtrade", details)
        try:
            if args.source:
                ingested = pipeline.ingest_from_source(session=session, source=args.source)
            else:
                commodity_codes = [None] if args.all_commodities else args.commodity_codes
                ingested = pipeline.ingest(
                    session=session,
                    reporter=args.reporter,
                    periods=args.periods,
                    commodity_codes=commodity_codes,
                    frequency=args.frequency,
                )
            finish_sync_run(session, run, "success", ingested)
        except Exception as exc:
            finish_sync_run(session, run, "failed", 0, details=f"{details}; error={exc}")
            raise

    print(f"Ingested or updated {ingested} UN Comtrade trade rows.")


if __name__ == "__main__":
    main()
