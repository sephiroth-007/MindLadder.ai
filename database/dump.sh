#!/usr/bin/env bash
set -euo pipefail

if [[ -z "${DATABASE_URL:-}" ]]; then
  echo "ERROR: DATABASE_URL is not set." >&2
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT_FILE="${1:-$SCRIPT_DIR/backup/local.dump}"
mkdir -p "$(dirname "$OUT_FILE")"

pg_dump "$DATABASE_URL" --data-only --no-owner --no-acl -f "$OUT_FILE"
echo "Database dumped to $OUT_FILE"

