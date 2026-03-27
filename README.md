# ExportIntel MVP

ExportIntel is an MVP export/import intelligence platform for African SMB exporters, with a Nigerian market starting point.

This repository includes:

- A `FastAPI` backend for commodities, trade opportunities, and commodity insights
- A `Next.js` frontend for search and dashboard workflows
- A PostgreSQL-backed backend with optional demo seed data
- Live UN Comtrade and NBS ingestion commands for importing real trade observations
- A buyer registry CSV importer for populating buyer verification leads
- Saved watchlists and lightweight alert feeds keyed by email for follow-up tracking
- `Docker Compose` for local development

## MVP Scope

The current implementation is optimized for an initial product question:

> Who is buying this product right now, and at what price?

It deliberately focuses on:

- Top commodity lookup by HS code or name
- Market opportunity ranking
- Commodity-level insights and recent prices
- Local seed data and clear extension points for UN Comtrade / NBS ingestion

## Project Structure

```text
backend/   FastAPI app, SQLModel models, seed pipeline
frontend/  Next.js app router UI
```

## Local Development

### 1. Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m app.bootstrap
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

The frontend runs on `http://localhost:3000` and expects the backend on `http://localhost:8000`.

When running in Docker:

- Browser requests use `NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1`
- Server-rendered Next.js requests use `INTERNAL_API_URL=http://backend:8000/api/v1`

## Docker

```bash
docker compose up --build
```

This starts:

- PostgreSQL on `localhost:5432`
- FastAPI on `localhost:8000`
- Next.js on `localhost:3000`

The shared `data/` directory is mounted into backend containers at `/app/data`, so local import files
like `data/buyers.example.csv` are available to CLI ingest commands.

If you already created a Docker Postgres volume from the older schema, recreate it once so the new `trade_currency` column exists:

```bash
docker compose down -v
docker compose up --build
```

## Live UN Comtrade Ingestion

Run a live import after the stack is up:

```bash
docker compose exec backend python -m app.ingest_un_comtrade \
  --reporter 566 \
  --period 2024 \
  --commodity 080131 \
  --commodity 180100
```

Notes:

- `566` is Nigeria's reporter code in UN Comtrade.
- Use repeated `--period` flags to ingest multiple years.
- Use repeated `--commodity` flags to ingest multiple HS codes.
- The importer now tries the official `comtradeapicall` Python package first, which is maintained under the `uncomtrade/comtradeapicall` repository.
- Without a subscription key, the official package uses preview-style extraction with smaller record limits.
- With `UN_COMTRADE_SUBSCRIPTION_KEY`, the importer can use `getFinalData(...)` from the official package.
- If an annual query such as `2025` returns zero rows, the importer now automatically falls back to monthly periods `202501` through `202512`.

If direct programmatic access returns the UN Comtrade web app HTML instead of data, ingest a downloaded export file instead:

```bash
docker compose exec backend python -m app.ingest_un_comtrade \
  --source /app/data/uncomtrade_2025_exports.csv \
  --period 2025 \
  --commodity 080131
```

Notes on file import:

- `--source` accepts either a local file path inside the container or a direct download URL.
- JSON and CSV exports are supported.
- When `--source` is provided, the importer skips direct API fetching.

To ingest all commodities for a reporter and period, use:

```bash
docker compose exec backend python -m app.ingest_un_comtrade \
  --reporter 566 \
  --period 2024 \
  --all-commodities
```

Notes on all-commodity ingestion:

- This omits the commodity filter and asks UN Comtrade for the full reporter-period slice.
- It can return a large result set and may be slower or more rate-limit sensitive than per-code imports.
- For large years, ingesting month-by-month is often safer.

## Sync Tracking

Every NBS or UN Comtrade ingest now records a sync run in the database.

You can inspect recent runs via:

```bash
curl http://localhost:8000/api/v1/sync-runs
```

The homepage also shows the latest sync runs in a banner.

## Scheduled Sync

An optional scheduler service is available through the `sync` Docker profile:

```bash
docker compose --profile sync up --build
```

Important notes:

- The scheduler is disabled by default and runs only when the `sync` profile is enabled.
- Configure periods, commodity codes, and NBS file sources using environment variables.
- The default scheduler example is intentionally conservative and uses a small UN Comtrade commodity list.
- For all-commodity UN Comtrade syncs, prefer running manual jobs or month-by-month batches unless you have a subscription key and are comfortable with larger pulls.

To enable scheduled all-commodity UN Comtrade syncs, set:

```yaml
SYNC_UNCOMTRADE_ALL_COMMODITIES: "true"
```

When this is enabled, `SYNC_UNCOMTRADE_COMMODITIES` is ignored.

For safer large scheduled pulls, you can also expand annual periods into monthly jobs automatically:

```yaml
SYNC_UNCOMTRADE_FREQUENCY: "A"
SYNC_UNCOMTRADE_EXPAND_ANNUAL_TO_MONTHLY: "true"
SYNC_UNCOMTRADE_PERIODS: "2025"
```

That turns `2025` into `202501` through `202512` and runs the scheduled sync in monthly mode.

## NBS Ingestion

The NBS importer is designed for the official quarterly "Foreign Trade in Goods Statistics" Excel tables published on the NBS microdata portal.

Example with the official Q1 2025 tables download:

```bash
docker compose exec backend python -m app.ingest_nbs \
  --source https://microdata.nigerianstat.gov.ng/index.php/catalog/84/download/1227 \
  --quarter 2025Q1
```

Example with a ZIP-based NBS release:

```bash
docker compose exec backend python -m app.ingest_nbs \
  --source https://microdata.nigerianstat.gov.ng/index.php/catalog/84/download/1285 \
  --quarter 2025Q2
```

Notes:

- NBS publishes quarterly foreign trade tables, not a stable public JSON API.
- The importer accepts either a direct XLSX download or a ZIP containing the workbook.
- Header detection is heuristic to tolerate minor workbook layout changes between releases.
- NBS trade values are stored with currency `NGN`; current opportunity scoring remains USD-only until FX normalization is added.

## Buyer Registry Import

The buyer verification desk is populated separately from trade data.

To bulk-load or update buyer leads from a CSV file:

```bash
docker compose exec backend python -m app.import_buyers \
  --source /app/data/buyers.example.csv
```

You can use the included sample file at [data/buyers.example.csv](/home/pedro-qamata/code/exportintel/data/buyers.example.csv).

Required CSV columns:

- `company_name`
- `country_code`
- `product_hs_code`
- `product_name`
- `verification_status`
- `verification_notes`
- `contact_email`
- `website`
- `minimum_order_tons`
- `last_verified_at`

Notes:

- Missing commodities are created automatically from the CSV.
- Existing buyer records are updated by `company_name + country_code + product_hs_code`.
- Country codes are normalized, so aliases like `MYS` and `MY` collapse to the same destination.

## API Endpoints

- `GET /api/v1/health`
- `GET /api/v1/opportunities`
- `GET /api/v1/search?q=cashew`
- `GET /api/v1/commodity/080131/insights`
- `GET /api/v1/watchlists?email=you@example.com`
- `POST /api/v1/watchlists`
- `GET /api/v1/alerts?email=you@example.com`

## Watchlists

The MVP now includes a lightweight watchlist desk at `http://localhost:3000/watchlists`.

It now works best with a lightweight account profile at `http://localhost:3000/account`.

This is not full secure authentication yet, but it gives watchlists a named home and lets the browser
remember the active user profile.

You can:

- save a commodity and optional buyer market
- choose whether to track it in `USD analytics` or `NBS bulletin` mode
- see a simple alert feed based on source freshness, market activity, and buyer availability

The active account is stored locally in the browser for convenience.

## Notes

- PostgreSQL is now the default local and Docker database.
- Demo seed data is optional and only runs automatically for an empty Docker database.
- The seed dataset is intentionally small and representative, not production-grade.
- NBS ingestion is based on official NBS quarterly table downloads from `microdata.nigerianstat.gov.ng`.
