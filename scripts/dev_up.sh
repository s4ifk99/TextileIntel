#!/usr/bin/env bash
# Start Postgres (Docker), apply migrations, seed companies. From repo root:
#   bash scripts/dev_up.sh
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if ! command -v docker >/dev/null 2>&1; then
  echo "ERROR: docker not found. Install Docker Engine + Compose, then re-run."
  echo "  Example (Ubuntu): sudo apt install docker.io docker-compose-plugin"
  echo "  Then: sudo usermod -aG docker \"\$USER\"  (log out/in), then re-run this script."
  exit 1
fi

export SKU_INTEL_DATABASE_URL="${SKU_INTEL_DATABASE_URL:-postgresql+psycopg://sku_intel:sku_intel@127.0.0.1:5432/sku_intel}"

echo "==> docker compose up -d"
docker compose up -d

echo "==> Waiting for PostgreSQL (up to 90s)..."
for _ in $(seq 1 90); do
  if docker compose exec -T postgres pg_isready -U sku_intel -d sku_intel >/dev/null 2>&1; then
    echo "==> Postgres is ready."
    break
  fi
  sleep 1
done

if ! docker compose exec -T postgres pg_isready -U sku_intel -d sku_intel >/dev/null 2>&1; then
  echo "ERROR: Postgres did not become ready. Try: docker compose logs postgres"
  exit 1
fi

if [[ ! -d .venv ]]; then
  echo "ERROR: .venv missing. Run: python3 -m venv .venv && . .venv/bin/activate && pip install -e ."
  exit 1
fi

# shellcheck source=/dev/null
source .venv/bin/activate

echo "==> alembic upgrade head"
alembic upgrade head

echo "==> sku-intel-worker seed-companies"
sku-intel-worker seed-companies

echo "==> Done. Next: daily pipeline (or cron scripts/daily_cron.sh)"
echo "    sku-intel-worker daily"
echo "    # or once: sku-intel-worker ingest --company dunelm --date \$(date -I) --limit 50"
