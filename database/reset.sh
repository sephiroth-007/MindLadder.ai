#!/usr/bin/env bash
set -euo pipefail

if [[ -z "${DATABASE_URL:-}" ]]; then
  echo "ERROR: DATABASE_URL is not set." >&2
  exit 1
fi

# Extract host from postgres://user:pass@host:port/db
host=""
if [[ "$DATABASE_URL" =~ @([^:/?]+) ]]; then
  host="${BASH_REMATCH[1]}"
fi

if [[ "$host" != "localhost" && "${FORCE:-0}" != "1" ]]; then
  echo "ERROR: Refusing to reset non-localhost database (host='$host'). Set FORCE=1 to override." >&2
  exit 1
fi

psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -c "TRUNCATE TABLE sessions CASCADE;"
echo "Database reset complete."

