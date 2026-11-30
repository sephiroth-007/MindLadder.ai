# Kids Creativity Card Engine

A one-day prototype for the CNCF Peshawar hackathon that **encourages creativity** by letting children contribute first through taps and drawings while keeping all state on the server and storing nothing about the child.

## Run locally

1. Start PostgreSQL (via Docker Compose or local PostgreSQL 16+):
   ```bash
   cp deploy/.env.example deploy/.env
   docker compose -f deploy/docker-compose.yml up -d db
   ```
2. Export `DATABASE_URL`, apply migrations, validate content, and run database checks:
   ```bash
   export DATABASE_URL="postgresql://card:card@localhost:5432/cardengine"
   ./database/migrate.sh
   ./database/check.sh
   python content/validate.py --paths
   ```
3. Start the backend from `backend/`:
   ```bash
   cd backend
   pip install -r requirements.txt
   uvicorn app.main:app --port 8000
   ```
4. Verify health: `curl http://localhost:8000/health`.

## Database reset, seed, and demo backup

- Reset all session and event data (`localhost` only unless `FORCE=1`):
  ```bash
  ./database/reset.sh
  ```
- Load 12 fake demo sessions across both topics:
  ```bash
  ./database/seed.sh
  ```
- Dump / restore a snapshot:
  ```bash
  ./database/dump.sh
  ./database/restore.sh database/backup/demo.sql
  ```
- Verify all 7 event types exist after seeding or an e2e run:
  ```bash
  psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f database/checks/008_seven_events.sql
  ```

## Hosted PostgreSQL (Supabase / Render)

- Require SSL on the connection string: `postgresql://<user>:<pass>@<host>:5432/<db>?sslmode=require` (pass `DATABASE_URL` via environment variable; never commit it).
- Keep the backend connection pool max size at `10` (fits free/starter hosted Postgres connection limits).
- Run `./database/migrate.sh` against the hosted `DATABASE_URL` before starting the backend.

## Run with Docker Compose

```bash
cp deploy/.env.example deploy/.env
docker compose -f deploy/docker-compose.yml up --build
```

Verify health: `curl http://localhost:8000/health`.

## Run on Kubernetes (kind / minikube)

1. Build and load the backend image (example for `kind`):
   ```bash
   docker build -f deploy/backend.Dockerfile -t card-engine-backend:latest .
   kind load docker-image card-engine-backend:latest
   ```
2. Create the namespace, migrations ConfigMap, config, and secrets (fill real keys in `deploy/k8s/secret.yaml` locally — never commit real values):
   ```bash
   kubectl apply -f deploy/k8s/namespace.yaml
   kubectl create configmap card-engine-migrations -n card-engine --from-file=database/migrations/
   kubectl apply -f deploy/k8s/configmap.yaml
   kubectl apply -f deploy/k8s/secret.yaml
   ```
3. Deploy Postgres, run the migration Job, and start the backend (`replicas: 1`):
   ```bash
   kubectl apply -f deploy/k8s/postgres.yaml
   kubectl apply -f deploy/k8s/migrate-job.yaml
   kubectl apply -f deploy/k8s/backend.yaml
   ```
4. Port-forward and check `/health`:
   ```bash
   kubectl -n card-engine port-forward svc/backend 8000:8000
   curl http://localhost:8000/health
   ```

## Environment variables

| Variable | Default | Used by |
| --- | --- | --- |
| `DATABASE_URL` | none (required) | backend, migrate scripts |
| `CORS_ORIGINS` | `http://localhost:5173` | backend |
| `CONTENT_DIR` | `../content` | backend, prewarm |
| `CARD_BUDGET_S` | `7` | backend |
| `MIN_INK_RATIO` | `0.01` | backend |
| `MAX_DRAWING_BYTES` | `300000` | backend |
| `GEMINI_API_KEY` | empty (canned lines only) | backend |
| `GEMINI_MODEL` | `gemini-2.5-flash` | backend |
| `GEMINI_TIMEOUT_S` | `8` | backend |
| `GEMINI_MAX_PER_SESSION` | `6` | backend |
| `GEMINI_DAILY_CAP` | `300` | backend |
| `AI_CACHE` | `on` | backend |
| `PEXELS_API_KEY` | empty (source skipped) | images |
| `IMAGE_TIMEOUT_S` | `4` | images |
| `IMAGE_CACHE_FILE` | `backend/images/cache.json` | images |
| `LOG_LEVEL` | `info` | backend |

## Cost limits & privacy

- **Gemini API:** key via `GEMINI_API_KEY` env var only, max **6 calls per session** (`GEMINI_MAX_PER_SESSION`), **300 calls/day** global cap (`GEMINI_DAILY_CAP`), **8s timeout** (`GEMINI_TIMEOUT_S`), in-memory cache (`AI_CACHE=on`), and canned fallback lines if unavailable. Run backend as **1 replica** (`replicas: 1`).
- **Privacy:** drawings are checked in memory and never stored in Postgres, disk, or logs; no child names or recordings are collected.
