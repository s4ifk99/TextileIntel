#!/usr/bin/env bash
# Daily pipeline for cron. Example: 15 6 * * * with SKU_INTEL_DATABASE_URL set.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
if [[ ! -d .venv ]]; then
  echo "ERROR: .venv missing in $ROOT" >&2
  exit 1
fi
# shellcheck source=/dev/null
source .venv/bin/activate
export SKU_INTEL_DATABASE_URL="${SKU_INTEL_DATABASE_URL:-postgresql+psycopg://sku_intel:sku_intel@127.0.0.1:5432/sku_intel}"
exec sku-intel-worker daily --quiet "$@"
