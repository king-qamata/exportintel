from __future__ import annotations

from datetime import datetime

from sqlmodel import Session

from app.models import SyncRun


def start_sync_run(session: Session, source: str, details: str) -> SyncRun:
    run = SyncRun(source=source, status="running", details=details, records_processed=0, started_at=datetime.utcnow())
    session.add(run)
    session.commit()
    session.refresh(run)
    return run


def finish_sync_run(session: Session, run: SyncRun, status: str, records_processed: int, details: str | None = None) -> None:
    run.status = status
    run.records_processed = records_processed
    run.finished_at = datetime.utcnow()
    if details is not None:
        run.details = details
    session.add(run)
    session.commit()
