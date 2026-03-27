from __future__ import annotations

from apscheduler.schedulers.blocking import BlockingScheduler
from sqlmodel import Session

from app.config import settings
from app.database import create_db_and_tables, engine
from app.pipelines.nbs_foreign_trade import NBSForeignTradePipeline
from app.pipelines.un_comtrade import UNComtradePipeline
from app.sync import finish_sync_run, start_sync_run


def expand_periods(periods: list[str], frequency: str, expand_annual_to_monthly: bool) -> tuple[list[str], str]:
    if frequency != "A" or not expand_annual_to_monthly:
        return periods, frequency

    expanded: list[str] = []
    for period in periods:
        cleaned = period.strip()
        if len(cleaned) == 4 and cleaned.isdigit():
            expanded.extend([f"{cleaned}{str(month).zfill(2)}" for month in range(1, 13)])
        else:
            expanded.append(cleaned)
    return expanded, "M"


def run_uncomtrade_sync() -> None:
    periods = [item.strip() for item in settings.sync_uncomtrade_periods.split(",") if item.strip()]
    commodities = [item.strip() for item in settings.sync_uncomtrade_commodities.split(",") if item.strip()]
    if not periods:
        print("UN Comtrade scheduler skipped: SYNC_UNCOMTRADE_PERIODS not configured.")
        return
    if not settings.sync_uncomtrade_all_commodities and not commodities:
        print("UN Comtrade scheduler skipped: SYNC_UNCOMTRADE_COMMODITIES not configured and all-commodities mode is disabled.")
        return

    periods, frequency = expand_periods(
        periods=periods,
        frequency=settings.sync_uncomtrade_frequency,
        expand_annual_to_monthly=settings.sync_uncomtrade_expand_annual_to_monthly,
    )
    commodity_codes = [None] if settings.sync_uncomtrade_all_commodities else commodities

    pipeline = UNComtradePipeline()
    if settings.sync_uncomtrade_all_commodities and not pipeline.subscription_key:
        print(
            "Warning: scheduled all-commodity UN Comtrade sync without UN_COMTRADE_SUBSCRIPTION_KEY may be truncated by preview limits."
        )

    with Session(engine) as session:
        details = (
            f"scheduled; periods={periods}; frequency={frequency}; "
            f"all_commodities={settings.sync_uncomtrade_all_commodities}; commodities={commodities}"
        )
        run = start_sync_run(session, "UNComtrade", details)
        try:
            ingested = pipeline.ingest(
                session=session,
                reporter=settings.sync_uncomtrade_reporter,
                periods=periods,
                commodity_codes=commodity_codes,
                frequency=frequency,
            )
            finish_sync_run(session, run, "success", ingested)
        except Exception as exc:
            finish_sync_run(session, run, "failed", 0, details=f"scheduled sync failed: {exc}")
            raise


def run_nbs_sync() -> None:
    sources = [item.strip() for item in settings.sync_nbs_sources.split(",") if item.strip()]
    quarters = [item.strip() for item in settings.sync_nbs_quarters.split(",") if item.strip()]
    if not sources or not quarters:
        print("NBS scheduler skipped: SYNC_NBS_SOURCES or SYNC_NBS_QUARTERS not configured.")
        return

    pipeline = NBSForeignTradePipeline()
    with Session(engine) as session:
        for source, quarter in zip(sources, quarters, strict=False):
            run = start_sync_run(session, "NBS", f"scheduled; source_file={source}; quarter={quarter}")
            try:
                ingested = pipeline.ingest(session=session, source=source, quarter=quarter)
                finish_sync_run(session, run, "success", ingested)
            except Exception as exc:
                finish_sync_run(session, run, "failed", 0, details=f"scheduled sync failed: {exc}")
                raise


def main() -> None:
    create_db_and_tables()
    if not settings.sync_enabled:
        print("Scheduler is disabled. Set SYNC_ENABLED=true to run scheduled ingestion.")
        return

    scheduler = BlockingScheduler()
    scheduler.add_job(run_uncomtrade_sync, "interval", hours=settings.sync_interval_hours, id="uncomtrade_sync")
    scheduler.add_job(run_nbs_sync, "interval", hours=settings.sync_interval_hours, id="nbs_sync")
    print(f"Starting scheduler with {settings.sync_interval_hours}-hour interval.")
    scheduler.start()


if __name__ == "__main__":
    main()
