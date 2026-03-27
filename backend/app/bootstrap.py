from sqlmodel import Session, select

from app.config import settings
from app.database import create_db_and_tables, engine
from app.models import Commodity
from app.seed import run_seed


def main() -> None:
    create_db_and_tables()

    if not settings.bootstrap_seed:
        print("Database tables ensured. Demo seed disabled.")
        return

    with Session(engine) as session:
        existing = session.exec(select(Commodity)).first()

    if existing:
        print("Database tables ensured. Existing data found, seed skipped.")
        return

    run_seed(reset_existing=False)


if __name__ == "__main__":
    main()
