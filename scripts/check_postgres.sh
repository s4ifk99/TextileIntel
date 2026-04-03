#!/usr/bin/env bash
# Quick checks when the UI says "Cannot connect to PostgreSQL".
set -euo pipefail
echo "=== Port 5432 (localhost) ==="
if command -v nc >/dev/null 2>&1; then
  if nc -z -w2 127.0.0.1 5432 2>/dev/null; then
    echo "OK: something is accepting TCP on 127.0.0.1:5432"
  else
    echo "FAIL: connection refused — Postgres is probably not running."
    echo "    Start it:  cd $(dirname "$0")/.. && docker compose up -d postgres"
    echo "    (Use sudo if Docker only works as root.)"
  fi
else
  echo "(install netcat-openbsd to test the port, or skip this check)"
fi

echo ""
echo "=== Docker daemon ==="
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
if docker info >/dev/null 2>&1; then
  echo "OK: current user can talk to Docker."
  if (cd "$ROOT" && docker compose ps postgres 2>/dev/null) | grep -q .; then
    (cd "$ROOT" && docker compose ps postgres)
  else
    echo "No postgres container from this project — run: cd \"$ROOT\" && docker compose up -d postgres"
  fi
else
  echo "FAIL: Docker permission denied or daemon not running."
  echo "    Fix:  sudo usermod -aG docker \"\$USER\"   then log out and back in."
  echo "    Or run:  sudo docker compose up -d postgres   (from your TextileIntel folder)"
fi

echo ""
echo "=== App database URL ==="
echo "Streamlit/workers read SKU_INTEL_DATABASE_URL or .env (see env.example)."
echo "Default: postgresql+psycopg://sku_intel:sku_intel@127.0.0.1:5432/sku_intel"
