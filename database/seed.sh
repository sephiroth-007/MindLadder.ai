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
  echo "ERROR: Refusing to seed non-localhost database (host='$host'). Set FORCE=1 to override." >&2
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SEED_DIR="$SCRIPT_DIR/seed"

shopt -s nullglob
files=("$SEED_DIR"/*.sql)
if [[ ${#files[@]} -eq 0 ]]; then
  echo "No seed files found in $SEED_DIR" >&2
  exit 1
fi

IFS=$'\n' sorted=($(printf '%s\n' "${files[@]}" | LC_ALL=C sort))
unset IFS

for f in "${sorted[@]}"; do
  echo "Seeding $(basename "$f")..."
  psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f "$f"
done

echo "Database seed complete."

