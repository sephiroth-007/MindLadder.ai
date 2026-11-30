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


