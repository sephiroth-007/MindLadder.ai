#!/usr/bin/env bash
set -euo pipefail

if [[ -z "${DATABASE_URL:-}" ]]; then
  echo "ERROR: DATABASE_URL is not set." >&2
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MIGRATIONS_DIR="$(dirname "$SCRIPT_DIR")/migrations"

echo "Running all migrations 3 times to verify idempotency..."
for run in 1 2 3; do
  echo "--- Run $run ---"
  shopt -s nullglob
  files=("$MIGRATIONS_DIR"/*.sql)
  if [[ ${#files[@]} -eq 0 ]]; then
    echo "No migration files found in $MIGRATIONS_DIR" >&2
    exit 1
  fi
  IFS=$'\n' sorted=($(printf '%s\n' "${files[@]}" | LC_ALL=C sort))
  unset IFS
  for f in "${sorted[@]}"; do
    echo "  Applying $(basename "$f")..."
    psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f "$f"
  done
done

echo "All 3 runs completed successfully. Migrations are idempotent."

