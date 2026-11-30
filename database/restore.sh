#!/usr/bin/env bash
set -euo pipefail

if [[ -z "${DATABASE_URL:-}" ]]; then
  echo "ERROR: DATABASE_URL is not set." >&2
  exit 1
fi

host=""
if [[ "$DATABASE_URL" =~ @([^:/?]+) ]]; then
  host="${BASH_REMATCH[1]}"
fi

if [[ "$host" != "localhost" && "${FORCE:-0}" != "1" ]]; then
  echo "ERROR: Refusing to restore non-localhost database (host='$host'). Set FORCE=1 to override." >&2
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
IN_FILE="${1:-$SCRIPT_DIR/backup/local.dump}"
if [[ ! -f "$IN_FILE" ]]; then
  echo "ERROR: Dump file not found: $IN_FILE" >&2
  exit 1
fi

psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -c "TRUNCATE TABLE sessions CASCADE;"
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f "$IN_FILE"
echo "Database restored from $IN_FILE"

