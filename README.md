# Kids Creativity Card Engine

A one-day prototype for the CNCF Peshawar hackathon. The child contributes first, clues are always available, and each card opens only after the child acts.

## Run the database

1. Copy the environment template:

```bash
cp deploy/.env.example deploy/.env
```

2. Start PostgreSQL with Docker Compose:

```bash
docker compose -f deploy/docker-compose.yml up -d db
```

3. Export `DATABASE_URL` and run the migrations and constraint checks:

```bash
export DATABASE_URL="postgresql://card:card@localhost:5432/cardengine"
./database/migrate.sh
./database/check.sh
```

To reset all session and event data on `localhost`:

```bash
./database/reset.sh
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



