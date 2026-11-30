#!/usr/bin/env bash
set -euo pipefail

if [[ -z "${DATABASE_URL:-}" ]]; then
  echo "ERROR: DATABASE_URL is not set." >&2
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CHECKS_DIR="$SCRIPT_DIR/checks"

shopt -s nullglob
files=("$CHECKS_DIR"/*.sql)
if [[ ${#files[@]} -eq 0 ]]; then
  echo "No check files found in $CHECKS_DIR" >&2
  exit 1
fi

IFS=$'\n' sorted=($(printf '%s\n' "${files[@]}" | LC_ALL=C sort))
unset IFS

for f in "${sorted[@]}"; do
  echo "Running check $(basename "$f")..."
  psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f "$f"
done

echo "All database checks passed."

