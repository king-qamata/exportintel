import argparse

from sqlmodel import Session

from app.database import create_db_and_tables, engine
from app.pipelines.buyer_registry import BuyerRegistryPipeline
from app.sync import finish_sync_run, start_sync_run


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Import buyer lead records from a CSV file or URL.")
    parser.add_argument(
        "--source",
        required=True,
        help="Path or URL to a CSV file with buyer lead records.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    create_db_and_tables()
    pipeline = BuyerRegistryPipeline()

    with Session(engine) as session:
        details = f"source_file={args.source}"
        run = start_sync_run(session, "BuyerRegistry", details)
        try:
            ingested = pipeline.ingest(session=session, source=args.source)
            finish_sync_run(session, run, "success", ingested)
        except Exception as exc:
            finish_sync_run(session, run, "failed", 0, details=f"{details}; error={exc}")
            raise

    print(f"Ingested or updated {ingested} buyer profiles.")


if __name__ == "__main__":
    main()
