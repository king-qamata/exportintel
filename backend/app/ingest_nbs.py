import argparse

from sqlmodel import Session

from app.database import create_db_and_tables, engine
from app.pipelines.nbs_foreign_trade import NBSForeignTradePipeline
from app.sync import finish_sync_run, start_sync_run


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Ingest NBS Foreign Trade in Goods tables into ExportIntel.")
    parser.add_argument(
        "--source",
        required=True,
        help="Path or URL to an NBS XLSX file or ZIP containing the workbook.",
    )
    parser.add_argument(
        "--quarter",
        required=True,
        help="Quarter label in the form 2025Q1 or 2025-Q1.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    create_db_and_tables()
    pipeline = NBSForeignTradePipeline()

    with Session(engine) as session:
        details = f"source_file={args.source}; quarter={args.quarter}"
        run = start_sync_run(session, "NBS", details)
        try:
            ingested = pipeline.ingest(session=session, source=args.source, quarter=args.quarter)
            finish_sync_run(session, run, "success", ingested)
        except Exception as exc:
            finish_sync_run(session, run, "failed", 0, details=f"{details}; error={exc}")
            raise

    print(f"Ingested or updated {ingested} NBS trade rows.")


if __name__ == "__main__":
    main()
