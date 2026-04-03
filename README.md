# SKU Intel

UK home-textiles assortment intelligence: crawl retailer sites, normalize SKUs, store daily snapshots, detect changes, emit reports.

## Setup

```bash
cd /path/to/TextileIntel
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

### One command: Postgres + migrations + seed

Requires **Docker** installed and your user able to run `docker` (see script output if not).

```bash
cd /path/to/TextileIntel
source .venv/bin/activate   # after pip install -e ".[dev]"
./scripts/dev_up.sh
```

This runs `docker compose up -d`, waits for PostgreSQL, `alembic upgrade head`, and `sku-intel-worker seed-companies`.

### Manual steps (same end state)

Start PostgreSQL (optional local):

```bash
docker compose up -d
```

Set the DB URL (app and Alembic use `SKU_INTEL_DATABASE_URL`; default matches compose):

```bash
export SKU_INTEL_DATABASE_URL=postgresql+psycopg://sku_intel:sku_intel@127.0.0.1:5432/sku_intel
alembic upgrade head
sku-intel-worker seed-companies
```

## Run

```bash
sku-intel-worker --help
sku-intel-worker seed-companies
sku-intel-worker ingest --company dunelm --date 2026-04-01
sku-intel-worker ingest --company dunelm --date 2026-04-01 --progress   # stderr progress + rough ETA
sku-intel-worker diff --company dunelm --date 2026-04-01
sku-intel-worker report --company dunelm --date 2026-04-01
```

**Ingest duration:** discovery (listing pages) is often **~1–4 minutes** for Dunelm; then each product URL is fetched separately (**~1–4 s each** is typical but varies). The default Dunelm crawl caps at **200** products — full runs are often **~10–25 minutes**. Use **`--limit N`** for a short test, **`--progress`** for ETA lines on stderr, or run ingest from the **Streamlit home page** expander for a progress bar and live estimate.

### Daily automation (refresh data every day)

One command runs **ingest → diff → report** for every **active** company that has a **registered site adapter** (today: Dunelm). Uses **today’s date** in local time unless you pass `--date`.

```bash
export SKU_INTEL_DATABASE_URL=postgresql+psycopg://sku_intel:sku_intel@127.0.0.1:5432/sku_intel
source .venv/bin/activate
sku-intel-worker daily              # verbose
sku-intel-worker daily --quiet    # cron-friendly logging
sku-intel-worker daily --company dunelm --limit 500
```

**Cron** (adjust paths and URL):

```cron
15 6 * * * SKU_INTEL_DATABASE_URL=postgresql+psycopg://sku_intel:sku_intel@127.0.0.1:5432/sku_intel /home/YOU/Projects/TextileIntel/scripts/daily_cron.sh
```

Or use `systemd.timer` / GitHub Actions on a schedule with the same `sku-intel-worker daily --quiet` line. After the job runs, open the Streamlit app and pick the new **as-of crawl date** (or refresh the page) to see updated rows.

**Note:** **Diff events** (price drops, adds, etc.) only appear starting from the **second** crawl day for a retailer—the first day has no prior snapshot to compare.

API:

```bash
uvicorn sku_intel.api.main:app --reload --app-dir src
```

From repo root, `pip install -e .` adds `src` to the package path so `sku_intel` imports resolve when using the installed env.

## Optional: Streamlit UI (internal purchasing / account view)

**Requires PostgreSQL.** If you see **“cannot connect to PostgreSQL”**, Postgres is not running on the URL in [`src/sku_intel/config.py`](src/sku_intel/config.py), or nothing is listening on **127.0.0.1:5432**.

### Fix “Cannot connect” (checklist)

1. **Start the database** (from the repo root):
   ```bash
   cd ~/Projects/TextileIntel
   docker compose up -d postgres
   ```
   If you get **permission denied** on the Docker socket, run `sudo usermod -aG docker "$USER"`, **log out and back in**, or use `sudo docker compose up -d postgres` once.

2. **Confirm port 5432** (optional): `bash scripts/check_postgres.sh`

3. **Set the URL** the app uses — copy [`env.example`](env.example) to `.env`, or:
   ```bash
   export SKU_INTEL_DATABASE_URL=postgresql+psycopg://sku_intel:sku_intel@127.0.0.1:5432/sku_intel
   ```

4. **Migrate + seed** (once): `alembic upgrade head` and `sku-intel-worker seed-companies` (venv active).

5. **Restart Streamlit** (or press **R**) so it picks up `.env` / env vars.

### Easiest fix (Docker): DB + UI together

```bash
cd /path/to/TextileIntel
docker compose up -d postgres
# One-time from host (same machine): migrate + seed
export SKU_INTEL_DATABASE_URL=postgresql+psycopg://sku_intel:sku_intel@127.0.0.1:5432/sku_intel
source .venv/bin/activate
alembic upgrade head && sku-intel-worker seed-companies
docker compose --profile ui up --build -d
# Open http://127.0.0.1:8501
```

The **streamlit** service uses `postgres` as the DB hostname inside Docker (see [`compose.yaml`](compose.yaml)); you still run **Alembic/seed from the host** against `127.0.0.1:5432` once.

### Streamlit on the host (venv)

Copy [`env.example`](env.example) to `.env` so `SKU_INTEL_DATABASE_URL` is set without exporting every time:

```bash
cp env.example .env
pip install -e ".[ui]"
docker compose up -d postgres
source .venv/bin/activate
alembic upgrade head && sku-intel-worker seed-companies
streamlit run src/sku_intel/ui/Home.py --server.address=127.0.0.1
```

Uses the same database URL as workers (`SKU_INTEL_DATABASE_URL` / `.env`). Intended for **internal** use (not hardened for public internet).

Sidebar: pick company and dates, then use **Overview**, **Browse assortment**, **Changes & signals**, and **Intelligence brief**.

## Optional: Playwright

```bash
pip install -e ".[browser]"
playwright install chromium
```
