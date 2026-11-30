# Backend & Database Build Plan (8 phases)

Kids Creativity Card Engine, CNCF Peshawar hackathon prototype.
Commit this file as `docs/backend-db-plan.md`.

Two developers, two agents, one repo. Dev A builds the backend. Dev B builds the database and data layer. After Phase 8 the backend and database are finished and wired together.

---

## 0. How to use this file

| Dev | ROLE (skill file) | May edit | Plan section |
| --- | --- | --- | --- |
| Dev A | `backend` | `backend/` except `backend/images/` | **Backend (Dev A)** |
| Dev B | `data-deploy` | `database/`, `content/`, `deploy/`, `docs/`, `README.md`, `backend/images/` | **Database & Data (Dev B)** |

`web/` belongs to a third developer. This plan only guarantees that the web developer gets a stable contract (Appendix A).

**Source of truth, in order:** `docs/architecture.md`, then `docs/contract.md`, then this file. This file fills gaps the architecture leaves open (Section 2). If `docs/contract.md` already exists in the repo when Phase 1 starts, it wins. Dev B reconciles Appendix A into it, **additions only, never renames**.

### Kickoff prompt for each agent (paste at the start of every phase)

> ROLE = backend. Read `docs/architecture.md`, `docs/contract.md`, `docs/backend-db-plan.md` and the card-engine-scope skill. Execute ONLY the **Backend (Dev A)** section of Phase N. Stay inside `backend/` (never `backend/images/`). Stop when the phase's "Done when" is true. Report files changed, anything skipped, and any `TODO(ask-dev)`.

> ROLE = data-deploy. Read `docs/architecture.md`, `docs/contract.md`, `docs/backend-db-plan.md` and the card-engine-scope skill. Execute ONLY the **Database & Data (Dev B)** section of Phase N. Stay inside `database/`, `content/`, `deploy/`, `docs/`, `README.md` and `backend/images/`. Stop when the phase's "Done when" is true. Report files changed, anything skipped, and any `TODO(ask-dev)`.

### Working rules (both devs)

1. Never write outside your own folders. If something in the other half is broken, write a short note: what failed, which file, what you expected. Do not fix it.
2. Do the phases in order. Do not start Phase N+1 until the Phase N gate is green on `main`.
3. Inside a phase, A and B work in parallel. Each phase lists **Needs from the other dev**. If it is not merged yet, build against your own fixture or stub inside your own folder.
4. No features, endpoints, tables, events, topics or screens beyond the architecture file. The only additions are the ones listed in Section 2.
5. Contract changes: additions only. Dev B edits `docs/contract.md`, tells the group chat, and both rebase before continuing.
6. Secrets only through environment variables. Never commit `.env`, API keys or passwords.
7. Never log or store a drawing, a recording or anything about the child.

### Git flow (this is what prevents connectivity surprises)

- Branches: `a/phase-N-short-name`, `b/phase-N-short-name`. One PR per dev per phase into `main`.
- Commit messages: `phase-N(a): ...` or `phase-N(b): ...`.
- Before opening a PR: `git pull --rebase origin main`, then run your own checks (listed in each phase).
- Merge order is stated in each phase. When both PRs are merged, **both devs** pull `main` into a clean state and run the phase gate together. Only if the gate is green, Dev B tags `phase-N`.
- If the gate fails, the dev whose file caused it fixes it in a follow-up PR. The tag waits.

---

## 1. Wiring constants (never change these without telling the group)

| Item | Value |
| --- | --- |
| Backend URL (local) | `http://localhost:8000` |
| Web dev origin (CORS) | `http://localhost:5173` |
| Postgres (local) | `localhost:5432`, db `cardengine`, user `card`, password `card` |
| `DATABASE_URL` | `postgresql://card:card@localhost:5432/cardengine` |
| Run backend | from `backend/`: `uvicorn app.main:app --port 8000` |
| Content location | `CONTENT_DIR`, default `../content` (relative to `backend/`) |
| Images package | `backend/images/`, imported in code as `from images import get_image` |
| Topics | `moon-animal`, `sky-blue` |
| Card id format | `{topic}:{step}` for steps 1 to 6, `{topic}:next` for What next? |
| Step numbers | 1 to 6 are steps, 7 is What next? |
| All other env vars | Appendix D |

---

## 2. Decisions this plan adds to the architecture (confirm in Phase 1, then they are locked)

The architecture file leaves these open. Both devs agree to them once, in Phase 1.

| # | Decision | Why |
| --- | --- | --- |
| D1 | Backend uses `psycopg` 3 with a connection pool and plain SQL. No ORM. | Fewer moving parts for a one-day build. |
| D2 | `sessions` gets three extra columns: `path`, `clue_level`, `ai_calls`. The base columns stay exactly as in the architecture. | The engine must remember the child's path, the current clue level and the Gemini call count across requests and restarts. |
| D3 | `step` 1 to 6 are the steps and **7 means What next?**. `completed_at` is set when step 6 is accepted (that is when `session_completed` fires). The API state values are `step` and `next_cards`. | One simple state machine, and the dashboard counts real completions. |
| D4 | Database **views** `v_session_summary` and `v_event_totals` (views, not tables). | Summary and dashboard numbers come from one tested query. |
| D5 | A drawing travels as a PNG in base64, at most 300 KB. The backend counts ink with Pillow, uses the image in memory only (for Gemini), and never stores or logs it. | "Enough ink" must be checked on the server, and nothing about the child is stored. |
| D6 | The Gemini comment lives in an in-memory slot for 10 minutes per session. It is never written to the database. | It describes the child's drawing, so it must not be stored. |
| D7 | "Let's find out together" is `POST /answer` with `reveal: true`. It is allowed only after 3 clues and advances **one** step using the step's `default_path`. | Gives a stuck child a way forward without a new endpoint. |
| D8 | What-next entries have a nullable `topic_id`. The sky-blue entries Clouds and Rainbow have `topic_id: null`, shown as Coming soon. | The architecture lists those choices, but only two topics exist. |
| D9 | The daily Gemini cap is an in-process counter. Run the backend as **one replica**. It resets on restart. | No extra table is allowed. |
| D10 | Every text field is 12 words or fewer, **including the reveal sentence in the architecture, which is 15 words and must be shortened by Dev B in Phase 2.** The backend refuses to start if any content field is over the limit. | Matches the reading-level rule and catches this early. |

---

## 3. Phase map

| Phase | Theme | Est. | Gate result |
| --- | --- | --- | --- |
| 1 | Foundation: contract, skeleton, schema | 40 min | `/health` shows DB ok, schema applied, contract frozen |
| 2 | Content and session start (read path) | 60 min | Both topics load, a session starts, step 1 card is served |
| 3 | Answer engine and summary (write path) | 75 min | Both topics playable end to end with events |
| 4 | Clues, limits, image function | 45 min | Clues work, caps exist, images function works alone |
| 5 | Images in cards, prefetch, fallback | 45 min | Every card has an image or a fallback within budget |
| 6 | Gemini drawing comment | 45 min | AI comment works and the flow never depends on it |
| 7 | Hardening and containers | 45 min | Concurrency safe, `docker compose up` runs the whole stack |
| 8 | Final integration and demo readiness | 30 min | Seven events proven, fresh-clone test passes |

If time runs out, cut from the bottom: the Kubernetes part of Phase 7 first, then Gemini polish in Phase 6. **Never cut Phases 1 to 5 or Phase 8.**

### Standard gate (run at the end of every phase, from a clean `main`)

```bash
docker compose -f deploy/docker-compose.yml up -d db
./database/migrate.sh                 # idempotent, safe to run twice
./database/check.sh                   # SQL checks (grows each phase)
python content/validate.py            # from Phase 2 onward
cd backend && pytest -q               # unit + contract tests
uvicorn app.main:app --port 8000 &    # then the phase-specific checks below
```

---

## 4. Phase 1: Foundation (contract, skeleton, schema)

**Goal:** the backend boots, talks to Postgres and answers `/health`, and the contract is frozen so nobody guesses an interface later.

### Backend (Dev A)

- [ ] Create `backend/` layout: `app/{main.py, config.py, db.py, api/, engine/, content/, ai/, events/, limits/}`, `tests/`, `requirements.txt`, `.env.example`. Packages: `fastapi`, `uvicorn[standard]`, `pydantic>=2`, `psycopg[binary,pool]`, `httpx`, `pillow`, `google-genai`, `pytest`, `pytest-asyncio`.
- [ ] `config.py`: read every variable in Appendix D with its default. Fail at startup with a clear message if `DATABASE_URL` is missing.
- [ ] `db.py`: async connection pool opened on startup and closed on shutdown, with small helpers (`fetch_one`, `fetch_all`, `execute`). Pool max size 10.
- [ ] `main.py`: CORS from `CORS_ORIGINS`. Global exception handlers return the error shape in Appendix A.3. Database failures return `503 db_unavailable`.
- [ ] `api/schemas.py`: Pydantic models for every shape in Appendix A.2, with `extra="forbid"` on request bodies.
- [ ] Request logging middleware: method, path, status, milliseconds only. **Never log bodies.**
- [ ] `GET /health` returns `status`, `db`, `topics`, `gemini_configured`. Return 503 with `status: "degraded"` when the DB is down.
- [ ] Tests: health with DB up and down, and one test that parses every example JSON in Appendix A.2 with the schemas.

### Database & Data (Dev B)

- [ ] `docs/contract.md`: copy Appendix A of this file. Reconcile with any existing contract (additions only).
- [ ] `database/migrations/001_init.sql`: Appendix B.1 exactly.
- [ ] `database/migrate.sh`: applies `migrations/*.sql` in filename order with `psql "$DATABASE_URL"`. Idempotent, no tracking table. Exits non-zero on any error.
- [ ] `database/reset.sh`: truncates `sessions` (cascade). Refuses to run when the host is not `localhost` unless `FORCE=1`.
- [ ] `deploy/docker-compose.yml` with only the `db` service for now: `postgres:16`, port 5432, the constants from Section 1, a healthcheck and a named volume. Add `deploy/.env.example`.
- [ ] `database/checks/001_constraints.sql` and `database/check.sh`. The checks try bad inserts and expect each to fail: unknown topic, step 0 and 8, unknown event type, non-object payload, payload over 1 KB, `clue_level` 4, `ai_calls` 7.
- [ ] `README.md`: a short "Run the database" section.

**Needs from the other dev:** nothing. A uses `DATABASE_URL`, B uses the schema in the appendix.
**Merge order:** B first (contract and schema), then A rebases.

### Done when

- Dev A: `uvicorn app.main:app` starts from `backend/` and `/health` returns `{"status":"ok","db":"ok",...}`.
- Dev B: from an empty Docker volume, `up -d db`, `migrate.sh` and `check.sh` pass, and running `migrate.sh` twice changes nothing.

### Phase gate (together)

1. Standard gate.
2. `curl localhost:8000/health` shows `db: ok`.
3. Stop the db container: `/health` returns 503 `degraded`. Start it again: `ok` without restarting the backend.
4. `psql "$DATABASE_URL" -c "\d sessions"` shows all columns from Appendix B.1.
5. Both devs read Section 2 and reply "D1 to D10 confirmed" in the group chat. Any change is made now in this file.

---

## 5. Phase 2: Content and session start (read path)

**Goal:** the backend loads the real lesson content, starts a session, and serves the current card (and only the current card).

### Backend (Dev A)

- [ ] `content/` loader: read every `CONTENT_DIR/*.json` at startup and validate with the rules in Appendix C. Any violation stops startup with the file, step and field in the message.
- [ ] Word-limit helper `check_words(text)`: at most 12 words (split on whitespace). Used on every content text field now and on AI lines in Phase 6.
- [ ] Resolve path-keyed fields: `resolve(field, path)` returns the string, or the entry for the session's path.
- [ ] `engine/store.py`: `create_session(topic)`, `get_session(id)` (404 `session_not_found`). Other session writes come in Phase 3.
- [ ] `POST /sessions` returns 201 with `session_id`, `topic`, `state`, `step`, `total_steps`. Unknown topic returns 422 `topic_unknown`.
- [ ] `GET /sessions/{id}/card`: build the card from content.
  - Text and image query are resolved by the session `path`.
  - Chips: guess chips are shuffled with `random.Random(f"{session_id}:{step}")` so a refresh keeps the same order; the My own idea chip is always last; non-guess chips keep the authored order.
  - `clues` shows `available: 3`, `used` from `clue_level`, and `reveal_available`.
  - `image` is `null` until Phase 5, `ai_comment` is `null` until Phase 6, `is_fallback` is `false`.
  - Step 7 returns the What next? card with the `next_cards` list.
  - **Never include anything about future cards.**
- [ ] `events/` module: `emit(session_id, type, card_no, payload)` using `INSERT ... ON CONFLICT DO NOTHING`. Emit `session_started` on create and `card_viewed` on first view of a step.
- [ ] Tests: a small fixture topic in `backend/tests/fixtures/` for fast unit tests, plus tests against the real content directory. Include a test that a 13-word text refuses to load.

### Database & Data (Dev B)

- [ ] `content/moon-animal.json` and `content/sky-blue.json`: complete, from architecture section 8, following Appendix C.
  - Every text, chip, clue and feedback line is 12 words or fewer. **Shorten the sky-blue reveal sentence** (for example: "Blue light bounces most in air, so we see it everywhere.").
  - 3 clues on every step. Path-keyed text, images and chips where the steps branch (moon: legs, no_nose, fur, wings; sky: sea, paint, air, own).
  - What-next entries as per D8.
- [ ] `content/schema.json` (JSON Schema) and `content/validate.py`: schema check plus every rule in Appendix C, including "every path-keyed field covers every path". Exit code 1 on any error with a readable message.
- [ ] `database/checks/002_dedupe.sql`: inserting a second `card_viewed` for the same session and step with `ON CONFLICT DO NOTHING` adds no row. Same for `fallback_card_shown`.
- [ ] `database/queries/`: read-only helper SQL for development and the demo: `recent_sessions.sql` and `events_for_session.sql`.

**Needs from the other dev:** A uses its own fixture until B's content is merged, then switches to the real directory.
**Merge order:** B first, then A.

### Done when

- Dev B: `python content/validate.py` passes, and fails with a readable message when a text is edited to 13 words.
- Dev A: the backend boots with the real content, and `POST /sessions` then `GET card` returns step 1 for both topics.

### Phase gate (together)

1. Standard gate.
2. For each topic: `POST /sessions`, then `GET card` twice. The result is identical both times (same chip order) and `events` has exactly one `card_viewed` and one `session_started`.
3. Copy `content/` to a temp folder, make one text 13 words, set `CONTENT_DIR` to it: the backend refuses to start and `validate.py` exits 1.
4. The card JSON validates against the schemas and has no future-step data.

---

## 6. Phase 3: Answer engine and summary (write path)

**Goal:** both topics can be played from step 1 to What next?, with deterministic paths, correct events, and a summary.

### Backend (Dev A)

- [ ] `POST /sessions/{id}/answer` with body `{card_id, chip_ids?, drawing_png_base64?}` (`reveal` is added in Phase 4).
  1. `card_id` must equal the session's current card, otherwise 409 `stale_card`.
  2. Validate by `input.kind`:
     - `chips`: exactly one chip id from the card. If it is the My own idea chip, a valid drawing is also required.
     - `multi_chips`: between `min` and `max` ids from the card, no duplicates, in tap order.
     - `draw`: a valid drawing is required. One optional starter chip id is allowed.
     - `ack`: no payload.
  3. A valid drawing means: base64 decodes, a PNG, within `MAX_DRAWING_BYTES`, and the share of non-transparent pixels is at least `MIN_INK_RATIO` (count with Pillow). Failures return 422 `invalid_answer` with a `reason` from Appendix A.3.
  4. A drawing that is not needed for the step is ignored and dropped.
- [ ] Path: on the step with `sets_path`, `path = path_map[first chip id]` (identity if no map).
- [ ] **Atomic advance** with one SQL statement: `UPDATE sessions SET step = step + 1, path = COALESCE($path, path), clue_level = 0 WHERE id = $id AND step = $current RETURNING *`. Zero rows means 409 `stale_card`. This makes double taps safe.
- [ ] Step 6 accepted: set `step = 7` and `completed_at = now()`, then emit `session_completed`. The answer response includes `creation` if the content defines it.
- [ ] Answer on the What next? card with a chip id: return `next_topic` (the chosen `topic_id`, or `null` for Coming soon). No state change, no event.
- [ ] Events by the rules in Appendix A.5: `own_idea_submitted` and `guess_chip_tapped`.
- [ ] Answer response: `accepted`, `state`, `step`, `feedback` (from the chip's content line, or `null`), `creation`, `next_topic`.
- [ ] `GET /sessions/{id}/summary` reads `v_session_summary`.
- [ ] Tests: full playthrough of every path in both topics (4 moon paths, 4 sky paths); invalid answers (blank PNG, wrong chip, too many chips, oversize); double submit; stale card; events match Appendix A.5.

### Database & Data (Dev B)

- [ ] `database/migrations/002_summary_view.sql`: `v_session_summary` (Appendix B.2).
- [ ] `database/checks/003_summary.sql`: create temporary sessions and events inside a transaction, assert each counter, roll back.
- [ ] `database/seed/demo_seed.sql` and `database/seed.sh`: about 12 clearly fake sessions with realistic events across both topics (some completed, some not, some with clues and fallbacks). No names or text. `seed.sh` refuses to run against a non-local host unless `FORCE=1`. `reset.sh` already clears them.
- [ ] `content/validate.py --paths`: for every possible path, walk steps 1 to 6 and prove there is text, chips and an image query for each (no missing key at runtime).
- [ ] Content QA: step 3 of the moon topic really depends on the **first** chip picked in step 2, and step 6 offers one true sentence per path.

**Needs from the other dev:** A needs B's migration 002 for `/summary`. Until it lands, A tests summary against its own temporary SQL.
**Merge order:** B first.

### Done when

- Dev A: a scripted playthrough of every path finishes at What next? with `completed_at` set.
- Dev B: migration 002, checks and seed run cleanly twice in a row.

### Phase gate (together)

1. Standard gate plus `python content/validate.py --paths`.
2. Run the playthrough for both topics and all 4 paths each, using a generated PNG with ink.
3. After one full run, `events` shows 1 `session_started`, 7 `card_viewed`, the expected `own_idea_submitted` or `guess_chip_tapped`, and 1 `session_completed`.
4. `GET summary` equals a hand count of those events.
5. A blank PNG returns 422 `no_ink`. Posting the same answer twice returns 200 then 409. Posting step 2's answer to step 1 returns 409.
6. `seed.sh` followed by `v_session_summary` returns plausible rows.

---

## 7. Phase 4: Clues, limits and the image function

**Goal:** clues work without ever advancing a card, cost limits exist, and the images function works on its own so Phase 5 can plug it in.

### Backend (Dev A)

- [ ] `POST /sessions/{id}/clue` with `{card_id}`:
  - stale card returns 409 `stale_card`.
  - atomic `UPDATE ... SET clue_level = clue_level + 1 WHERE clue_level < 3 RETURNING`.
  - returns `{level, text, used, remaining, reveal_available}`.
  - at level 3, asking again returns the level 3 clue again and changes nothing.
  - emit `clue_used {level}` only when the level really increased.
  - **Clues never change `step`.**
- [ ] `reveal: true` in `/answer` (D7): allowed only when `clue_level == 3` (otherwise 422 `reveal_locked`). It advances exactly one step with the step's `default_path`, emits no own-idea or guess event, and resets `clue_level`.
- [ ] `limits/` module:
  - request body cap middleware (413 `payload_too_large`).
  - `can_call_ai(session_id)`: atomic `UPDATE sessions SET ai_calls = ai_calls + 1 WHERE id = $id AND ai_calls < GEMINI_MAX_PER_SESSION RETURNING`.
  - `daily_ok()`: in-process counter keyed by UTC date, compared to `GEMINI_DAILY_CAP`.
  - Unit tests for both (used in Phase 6).
- [ ] Card `clues` field now reflects real values.
- [ ] Tests: clue levels 1, 2, 3, 3; the fourth ask is harmless; the step never changes; reveal before 3 clues is rejected; reveal after 3 clues advances once.

### Database & Data (Dev B)

- [ ] **Images function** in `backend/images/` (Dev B only):
  - `async def get_image(query, source=None, timeout_s=None) -> dict` (Appendix A.4). It **never raises** and always returns within `timeout_s` (default `IMAGE_TIMEOUT_S`).
  - Sources: Wikimedia Commons (MediaWiki API), NASA Image and Video Library, and Pexels (skipped if `PEXELS_API_KEY` is empty). `source` is a hint that picks the source to try first.
  - Allowlist: result URLs must be HTTPS and on `upload.wikimedia.org`, `images-assets.nasa.gov` or `images.pexels.com`. Anything else is rejected.
  - Take the top allowed result. Build a short credit line ("Photo: author, source").
  - Cache: in-memory plus a JSON file at `IMAGE_CACHE_FILE`, cache first, network second.
  - Fallback: a small inline SVG as a `data:` URI with `is_fallback: true`.
  - A command line check: `python -m images "moon surface craters"` prints the result.
  - Tests in `backend/images/tests/` with mocked HTTP (success, slow, 500, bad host, empty results).
- [ ] **Hosted Postgres**: create the hosted database (Supabase or Render), run `migrate.sh` against it with `sslmode=require`, and give Dev A the `DATABASE_URL` privately (not in git). Note pool sizing and SSL in `README.md`.
- [ ] `database/checks/004_clue_ai_limits.sql`: `clue_level` and `ai_calls` limits are enforced by the database as well as by the app.

**Needs from the other dev:** nothing blocks. A does not call `get_image` until Phase 5.
**Merge order:** either. B's images PR should merge before Phase 5 starts.

### Done when

- Dev A: the clue and reveal tests pass and the step never moves on a clue.
- Dev B: `python -m images "<query>"` returns a real result in under 4 seconds with network, and the fallback without it; hosted DB migrated.

### Phase gate (together)

1. Standard gate (including images tests).
2. Clue sequence on one card gives levels 1, 2, 3, 3. `events` has exactly 3 `clue_used`. `step` is unchanged. `reveal: true` is rejected before the 3rd clue and works after it, moving exactly one step.
3. Point the backend at the **hosted** `DATABASE_URL`: `/health` is ok and a full session runs.
4. Turn off the network: `python -m images "x"` returns the fallback within the timeout and does not raise.

---

## 8. Phase 5: Images in cards, prefetch and fallback

**Goal:** every card carries an image (or a safe fallback), the next card is warmed while the child works, and a slow card never blocks past the budget.

### Backend (Dev A)

- [ ] Card assembly calls `images.get_image(query, source, timeout_s)` for the card image, creation image and each What next? entry. Map the result to `image: {url, credit, alt}`.
- [ ] Card budget: wrap the assembly in `asyncio.wait_for(..., CARD_BUDGET_S)` (7 seconds, so the web's 8-second fallback never has to trigger). On timeout return the prewritten text-only card with `is_fallback: true`.
- [ ] Fallback events: if any image came back `is_fallback`, or the budget was hit, set `is_fallback: true` and emit `fallback_card_shown {reason: "image" | "timeout"}` (deduped by the database index).
- [ ] Prefetch: after serving card N, and again right after accepting an answer (when the new `path` is known), start `asyncio.create_task(images.get_image(...))` for the next card's queries. Never await it and swallow its errors. At step 6 accepted, warm the What next? images.
- [ ] Tests: a patched slow `get_image` returns a fallback card in under 7.5 seconds with one `fallback_card_shown`; a refresh does not add a second one; prefetch makes the next GET fast.

### Database & Data (Dev B)

- [ ] `backend/images/prewarm.py`: loads `content/*.json`, collects every image query across every path, resolves each, writes `IMAGE_CACHE_FILE`, and prints a table of query, source, credit. It exits non-zero if any query resolved to the fallback.
- [ ] Run it and **commit the cache file** so the demo does not depend on live image APIs.
- [ ] `docs/image-review.md`: every query with its chosen image URL, reviewed by a person for child-appropriateness. Replace weak results by pinning a better URL in the cache.
- [ ] `database/dump.sh` and `database/restore.sh`: `pg_dump` and restore for a fast demo reset (output is gitignored).
- [ ] `database/checks/005_fallback.sql`: two `fallback_card_shown` for the same session and card keeps one row.

**Needs from the other dev:** A needs B's images function merged (Phase 4).
**Merge order:** B first.

### Done when

- Dev A: both topics return an image or fallback on every card, always within budget.
- Dev B: prewarm reports zero fallbacks and the cache file is committed.

### Phase gate (together)

1. Standard gate.
2. Run `prewarm.py`: zero fallbacks.
3. Play both topics with the network off. The backend answers every request using cached results. (The browser still needs internet to show remote pictures, so run the final demo with a connection.)
4. With an empty cache and `IMAGE_TIMEOUT_S=0.01`: every card still returns in time with `is_fallback: true`, and `events` shows exactly one `fallback_card_shown` per fallback card.
5. `docs/image-review.md` is complete and nothing questionable remains.

---

## 9. Phase 6: Gemini drawing comment

**Goal:** the AI adds a friendly one-line comment on the child's drawing, and the flow works exactly the same when it fails.

### Backend (Dev A)

- [ ] `ai/` module: `comment_on_drawing(png_bytes, topic, step, chip_id) -> {praise, question} | None`.
  - Gemini client (key from env only), cheap model from `GEMINI_MODEL`, JSON output, timeout `GEMINI_TIMEOUT_S`.
  - Prompt: child-friendly, describe only what is drawn, never mention the child, at most 12 words each for `praise` and `question`, question ends with `?`.
  - Validate the reply: valid JSON, both fields present, both pass `check_words`, no URLs. Anything else returns `None`.
- [ ] Trigger: when a step has `ai_on_answer: true` and the answer is accepted, if `limits.can_call_ai` and `limits.daily_ok` allow, start the call as a background task and keep the task in memory for that session (D6). The answer returns immediately.
- [ ] Cache keyed by `(topic, step, chip_id or "own")` when `AI_CACHE=on`. A cache hit skips Gemini and does not use up the session budget.
- [ ] On `GET card` for a step with `show_ai_comment: true`: wait for the pending task for at most the remaining card budget. On result, use it. Otherwise use the step's `canned_ai`. If the AI part failed, emit `fallback_card_shown {reason: "ai"}`.
- [ ] Drop the PNG bytes as soon as the call ends. Purge slots older than 10 minutes. Logs must never contain image data.
- [ ] Tests with a fake Gemini client: success, slow, invalid JSON, 13-word reply, exception, key missing, session budget used up, daily cap reached. The flow must complete in every case.

### Database & Data (Dev B)

- [ ] Content: every `ai_on_answer` step has `canned_ai` on the next step with `show_ai_comment: true`. Update `validate.py` to enforce it (rule V7).
- [ ] `database/migrations/003_event_totals.sql`: `v_event_totals` (Appendix B.3) for the dashboard and the optional Grafana panel.
- [ ] `database/checks/006_privacy_audit.sql`: asserts every event payload only contains the allowed keys from Appendix A.5 and that no `text` columns hold free text. Run it after seed and after the end-to-end run.
- [ ] Refresh the demo seed so `v_event_totals` shows a believable own-ideas vs guesses split.

**Needs from the other dev:** A needs the `canned_ai` content. A's tests use the fixture until B merges.
**Merge order:** B first.

### Done when

- Dev A: with a key, step 2 shows a valid comment. Without a key, with a timeout, or with a bad reply, step 2 shows the canned line and the child never notices.
- Dev B: privacy audit passes and `v_event_totals` returns numbers.

### Phase gate (together)

1. Standard gate (including the privacy audit).
2. With a real key: play moon step 1 with a drawing. Step 2 shows `ai_comment` with two lines of 12 words or fewer.
3. Unset the key, then set `GEMINI_TIMEOUT_S=0.01`: both runs complete with the canned line.
4. A second session with the same step-1 chip uses the cache. `ai_calls` stays at 0 for it.
5. Search logs and the database for base64 or PNG bytes: nothing found.

---

## 10. Phase 7: Hardening and containers

**Goal:** the backend survives real use, and the whole stack starts with one command.

### Backend (Dev A)

- [ ] Concurrency: two parallel answers for the same card give one 200 and one 409 (test it). Many parallel `GET card` calls create one `card_viewed`.
- [ ] Failure handling: DB down returns 503 `db_unavailable` and recovers by itself. Content error stops startup with a clear message. Unknown fields in a request return 422.
- [ ] Add a request id to logs. Confirm no secret or body is ever logged.
- [ ] Contract test: every response model matches the examples in `docs/contract.md`.
- [ ] Light load test in `backend/tests/`: 50 concurrent sessions through a few steps, with a target p95 under 300 ms for a cached card.
- [ ] Graceful shutdown (close the pool, cancel background tasks) and a clean startup log of topics and settings (without secrets).

### Database & Data (Dev B)

- [ ] `deploy/backend.Dockerfile`: python slim, non-root user, copies `backend/` and `content/`, has a healthcheck on `/health`.
- [ ] `deploy/docker-compose.yml`: `db`, a one-shot `migrate` service (runs `migrate.sh`, waits for db healthy), and `backend` (waits for `migrate` to finish). Reads `deploy/.env`. A commented `web` service for the web developer.
- [ ] `deploy/k8s/` (kind or minikube): namespace, `ConfigMap`, `Secret` template with no real values, `migrate` Job, backend `Deployment` with **replicas: 1** (D9) and a Service, and a Postgres Deployment with a volume (or an external hosted DB note). Instructions in `README.md`.
- [ ] Optional: migration `004` creates a least-privilege `card_app` role (SELECT, INSERT, UPDATE only, no DDL). The password comes from an env variable and is never committed.
- [ ] `database/checks/007_idempotent.sh`: run all migrations three times in a row on a fresh volume. Nothing may fail.

**Needs from the other dev:** B's Dockerfile needs A's `requirements.txt` and start command (from Phase 1).
**Merge order:** either, then test together.

### Done when

- Dev A: concurrency and failure tests pass.
- Dev B: from a clean clone, `docker compose -f deploy/docker-compose.yml up --build` brings up db, migration and backend, all healthy.

### Phase gate (together)

1. Standard gate.
2. Clean clone, `cp deploy/.env.example deploy/.env`, `docker compose up --build`: `/health` is ok.
3. Play both topics through the container.
4. While a session is mid-run, stop the db container. Requests return 503 with the error shape. Start it again: the same session continues.
5. (Could) the Kubernetes manifests deploy on kind with one backend replica.

---

## 11. Phase 8: Final integration and demo readiness

**Goal:** prove every architecture requirement in one run and make the repo easy for anyone to start.

### Backend (Dev A)

- [ ] `backend/tests/e2e_demo.py`: through HTTP only, play both topics on all 4 paths each with a generated PNG. Assert every response against the contract. Print a compact events summary.
- [ ] Fallback drill: run the same script with no network and no Gemini key. It must complete.
- [ ] Remove or resolve every `TODO(ask-dev)`. Anything left is listed in your final report.
- [ ] Confirm `/openapi.json` matches `docs/contract.md`.
- [ ] Freeze: no new features, only fixes.

### Database & Data (Dev B)

- [ ] `database/checks/008_seven_events.sql`: after the e2e run, all seven event types exist: `session_started`, `card_viewed`, `own_idea_submitted`, `guess_chip_tapped`, `clue_used`, `session_completed`, `fallback_card_shown`. (The e2e script must trigger clues and a fallback so all seven appear.)
- [ ] Final demo data: refresh the seed, run `dump.sh` once, and store the dump as `database/backup/demo.sql` (fake data only).
- [ ] `README.md`: run locally, run with Docker, run on Kubernetes, the env table (Appendix D), the reset and seed commands, and the cost limits.
- [ ] `docs/demo-script.md` (2 minutes, both topics, shows a clue, a fallback and the dashboard numbers) and `docs/architecture-diagram.md` (a Mermaid diagram).
- [ ] Wording check in docs: say "encourages creativity", never "guarantees" or "proves" (architecture weak spot).

**Needs from the other dev:** both depend on all earlier phases being merged.
**Merge order:** either, then final test together.

### Done when

- Both: the final gate below is green on a **fresh clone** of `main`.

### Phase gate (together, the release gate)

1. Standard gate on a fresh clone.
2. `e2e_demo.py` passes with network, then again with network and key off.
3. `database/checks/008_seven_events.sql` passes.
4. **Teammate test:** Dev A clones fresh and follows only `README.md`. The full stack runs in under 10 minutes without asking Dev B anything.
5. Reset and seed: `reset.sh` then `seed.sh` gives a clean demo database.
6. Hand the web developer the final `docs/contract.md` and the backend URL. They confirm the web app works against it.
7. Tag `phase-8`, then `v1-demo`.

---

## 12. Coverage matrix: nothing from the architecture gets missed

| Architecture requirement | Phase |
| --- | --- |
| Two topics, exactly 6 steps, then What next? with 2 to 3 picture choices | 2 (content), 3 (engine) |
| Server-held state machine (step 1 to 6, next_cards, completed) | 3 |
| Only the current card is ever returned | 2, 3 |
| Taps and drawing only, drawing needs enough ink | 3 |
| Fixed locks: 3 shuffled guess chips plus My own idea | 2 (shuffle), 3 (validation) |
| Chips map to paths deterministically | 3 |
| Clues are side cards, 3 levels, never add steps or unlock cards | 4 |
| Let's find out together after 3 clues | 4 |
| Pictures fetched from curated sources, cached, prewarmed, credit line, fallback image | 4, 5 |
| Prefetch of the next card while the child works | 5 |
| Skeleton and prewritten fallback after 8 seconds (backend budget 7 seconds) | 5 |
| Gemini is garnish only: one call, canned fallback, flow never depends on it | 6 |
| Cost control: key in env, 6 per session, daily cap, cheap model, 8 s timeout, cache | 4 (limits), 6 (use) |
| Every text field 12 words or fewer, checked in code | 2, 6 |
| Nothing about the child is stored | 1 (constraints), 3, 6 (audit) |
| Events: the seven final events | 2, 3, 4, 5, 6, proven in 8 |
| Dashboard numbers (own ideas vs guesses, clues, completion, fallbacks) | 3 (summary), 6 (totals) |
| PostgreSQL schema, migrations, seed data | 1, 3, 6 |
| Content bank in JSON | 2 |
| Docker, docker-compose, Kubernetes | 7 |
| README, demo script, architecture diagram | 8 |
| Weak spots (scribble, slow API, wording) | 3 + 6 (ink and canned lines), 5 (fallback), 8 (wording) |
| Demo checklist (both topics, locks, clues, skeleton, fallback, seven events, backup) | 8 |

## 13. Definition of done (backend and database)

All of these are true on a fresh clone of `main`:

- [ ] Every endpoint in Appendix A.1 works and matches the contract.
- [ ] Both topics can be completed on every path with correct events.
- [ ] The database is created only by the migrations and passes every check in `database/check.sh`.
- [ ] No drawing, name, recording or free text exists in the database or the logs.
- [ ] The flow still works with no network, no Gemini key and no image API.
- [ ] `docker compose up --build` starts the stack and the e2e script passes.
- [ ] The README lets a new developer start everything alone.

---

# Appendix A: Contract (seed text for `docs/contract.md`)

If `docs/contract.md` already exists, it wins. Add anything missing, never rename.

## A.1 Endpoints

| Method and path | Request | Response |
| --- | --- | --- |
| `POST /sessions` | `{"topic": "moon-animal"}` | 201 session meta |
| `GET /sessions/{id}/card` | none | card |
| `POST /sessions/{id}/answer` | answer body | answer result |
| `POST /sessions/{id}/clue` | `{"card_id": "..."}` | clue result |
| `GET /sessions/{id}/summary` | none | summary |
| `GET /health` | none | health |

## A.2 Shapes (examples are used by tests)

Session meta:
```json
{"session_id": "5f1c9a52-8a4e-4a2a-9e0b-2d1d6a9c1b11", "topic": "moon-animal", "state": "step", "step": 1, "total_steps": 6}
```

Card (`state` is `step` or `next_cards`; `step` is `null` for next_cards):
```json
{
  "session_id": "5f1c9a52-8a4e-4a2a-9e0b-2d1d6a9c1b11",
  "topic": "sky-blue",
  "state": "step",
  "step": 1,
  "total_steps": 6,
  "card_id": "sky-blue:1",
  "text": "Why do you think the sky is blue?",
  "image": {"url": "https://upload.wikimedia.org/...", "credit": "Photo: Author, Wikimedia Commons", "alt": "Blue sky"},
  "input": {
    "kind": "chips",
    "min": 1,
    "max": 1,
    "chips": [
      {"id": "air", "label": "The air", "own_idea": false},
      {"id": "sea", "label": "The sea", "own_idea": false},
      {"id": "paint", "label": "Paint", "own_idea": false},
      {"id": "own", "label": "My own idea", "own_idea": true}
    ]
  },
  "clues": {"available": 3, "used": 0, "reveal_available": false},
  "ai_comment": null,
  "is_fallback": false,
  "next_cards": null
}
```

`input.kind` is one of `draw`, `chips`, `multi_chips`, `ack`. `image` may be `null`. `ai_comment` is `{"praise": "...", "question": "..."}` or `null`. When `state` is `next_cards`: `card_id` is `{topic}:next`, `input` is `null`, and `next_cards` is `[{"id": "...", "label": "...", "image": {...}|null, "topic_id": "moon-animal"|null}]`.

Answer body (`extra` fields are rejected):
```json
{"card_id": "sky-blue:1", "chip_ids": ["own"], "drawing_png_base64": "iVBORw0KGgo...", "reveal": false}
```
All fields except `card_id` are optional. `drawing_png_base64` is a PNG of at most 300 KB.

Answer result:
```json
{"accepted": true, "state": "step", "step": 2, "feedback": "The sea and sky do look alike!", "creation": null, "next_topic": null}
```
`creation` is `{"text": "...", "image": {...}|null}` or `null`. `next_topic` is only set when answering a What next? card.

Clue result:
```json
{"level": 1, "text": "Think about a glass of air.", "used": 1, "remaining": 2, "reveal_available": false}
```

Summary:
```json
{"session_id": "5f1c9a52-8a4e-4a2a-9e0b-2d1d6a9c1b11", "topic": "moon-animal", "steps_done": 6, "completed": true, "own_ideas": 2, "guesses_tapped": 1, "clues_used": 1, "fallbacks": 0}
```

Health:
```json
{"status": "ok", "db": "ok", "topics": ["moon-animal", "sky-blue"], "gemini_configured": true}
```

## A.3 Errors

Shape: `{"error": {"code": "...", "message": "...", "reason": "..."}}` (`reason` only for `invalid_answer`).

| HTTP | code | When |
| --- | --- | --- |
| 404 | `session_not_found` | unknown session id |
| 409 | `stale_card` | `card_id` is not the current card, or a parallel answer won |
| 413 | `payload_too_large` | body over the size cap |
| 422 | `topic_unknown` | topic is not in content |
| 422 | `invalid_answer` | reason: `no_ink`, `bad_drawing`, `bad_chip`, `chip_count`, `missing_drawing`, `reveal_locked`, `unexpected_payload` |
| 503 | `db_unavailable` | database cannot be reached |
| 500 | `internal_error` | anything else, no internals leaked |

## A.4 Images function (Dev B provides, Dev A calls)

```python
# backend/images/__init__.py
async def get_image(query: str, source: str | None = None, timeout_s: float | None = None) -> dict:
    """Never raises. Always returns within timeout_s.
    {"url": str, "credit": str, "alt": str,
     "source": "wikimedia" | "nasa" | "pexels" | "cache" | "fallback",
     "is_fallback": bool}"""
```

## A.5 Events

Exactly seven types. Payloads hold ids and numbers only, never free text.

| type | `card_no` | payload | When |
| --- | --- | --- | --- |
| `session_started` | null | `{"topic"}` | session created |
| `card_viewed` | 1 to 7 | `{"topic", "card_id"}` | first GET of a card (once per card) |
| `own_idea_submitted` | step | `{"topic"}` | a draw step answered with no starter chip or with My own idea, or a chips step answered with My own idea plus drawing |
| `guess_chip_tapped` | step | `{"chip_id"}` | on a `guess_step`, a non-own chip is tapped |
| `clue_used` | step | `{"level"}` | the clue level really went up |
| `session_completed` | 6 | `{"topic", "clues_total"}` | step 6 accepted |
| `fallback_card_shown` | card | `{"reason": "image" \| "timeout" \| "ai"}` | a card used fallback content (once per card) |

Chip taps on non-guess steps (features, yes or no, colors, fixes) log no extra event.

---

# Appendix B: SQL

## B.1 `database/migrations/001_init.sql`

```sql
CREATE TABLE IF NOT EXISTS sessions (
  id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  topic        text NOT NULL CHECK (topic IN ('moon-animal', 'sky-blue')),
  step         int  NOT NULL DEFAULT 1 CHECK (step BETWEEN 1 AND 7),
  path         text NULL,
  clue_level   int  NOT NULL DEFAULT 0 CHECK (clue_level BETWEEN 0 AND 3),
  ai_calls     int  NOT NULL DEFAULT 0 CHECK (ai_calls BETWEEN 0 AND 6),
  created_at   timestamptz NOT NULL DEFAULT now(),
  completed_at timestamptz NULL
);

CREATE TABLE IF NOT EXISTS events (
  id         bigserial PRIMARY KEY,
  session_id uuid NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
  type       text NOT NULL CHECK (type IN (
               'session_started', 'card_viewed', 'own_idea_submitted',
               'guess_chip_tapped', 'clue_used', 'session_completed',
               'fallback_card_shown')),
  card_no    int  NULL CHECK (card_no BETWEEN 1 AND 7),
  payload    jsonb NOT NULL DEFAULT '{}'::jsonb
               CHECK (jsonb_typeof(payload) = 'object' AND length(payload::text) <= 1024),
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS events_session_idx ON events (session_id, created_at);
CREATE INDEX IF NOT EXISTS events_type_idx    ON events (type);
CREATE UNIQUE INDEX IF NOT EXISTS events_card_viewed_once
  ON events (session_id, card_no) WHERE type = 'card_viewed';
CREATE UNIQUE INDEX IF NOT EXISTS events_fallback_once
  ON events (session_id, card_no) WHERE type = 'fallback_card_shown';
```

## B.2 `database/migrations/002_summary_view.sql`

```sql
CREATE OR REPLACE VIEW v_session_summary AS
SELECT s.id AS session_id,
       s.topic,
       LEAST(s.step - 1, 6) AS steps_done,
       (s.completed_at IS NOT NULL) AS completed,
       COUNT(*) FILTER (WHERE e.type = 'own_idea_submitted')  AS own_ideas,
       COUNT(*) FILTER (WHERE e.type = 'guess_chip_tapped')   AS guesses_tapped,
       COUNT(*) FILTER (WHERE e.type = 'clue_used')           AS clues_used,
       COUNT(*) FILTER (WHERE e.type = 'fallback_card_shown') AS fallbacks
FROM sessions s
LEFT JOIN events e ON e.session_id = s.id
GROUP BY s.id;
```

## B.3 `database/migrations/003_event_totals.sql`

```sql
CREATE OR REPLACE VIEW v_event_totals AS
SELECT s.topic,
       COUNT(DISTINCT s.id) AS sessions,
       COUNT(DISTINCT s.id) FILTER (WHERE s.completed_at IS NOT NULL) AS completed_sessions,
       COUNT(*) FILTER (WHERE e.type = 'own_idea_submitted')  AS own_ideas,
       COUNT(*) FILTER (WHERE e.type = 'guess_chip_tapped')   AS guesses_tapped,
       COUNT(*) FILTER (WHERE e.type = 'clue_used')           AS clues_used,
       COUNT(*) FILTER (WHERE e.type = 'fallback_card_shown') AS fallbacks
FROM sessions s
LEFT JOIN events e ON e.session_id = s.id
GROUP BY s.topic;
```

---

# Appendix C: Content file rules (`content/*.json`)

Each topic file:

```json
{
  "id": "moon-animal",
  "title": "Moon animal",
  "next_text": "What do you want to find out next?",
  "steps": [ /* exactly 6 */ ],
  "next_cards": [ {"id": "sky", "label": "Why is the sky blue?", "image_query": "blue sky", "image_source": "wikimedia", "topic_id": "sky-blue"} ]
}
```

One step:

```json
{
  "n": 2,
  "input": {"kind": "multi_chips", "min": 1, "max": 4,
            "chips": [{"id": "legs", "label": "Legs"}, {"id": "no_nose", "label": "No nose"},
                      {"id": "fur", "label": "Fur"}, {"id": "wings", "label": "Wings"}]},
  "text": "Tap what your animal has.",
  "image_query": null,
  "image_source": null,
  "sets_path": true,
  "path_map": {"legs": "legs", "no_nose": "no_nose", "fur": "fur", "wings": "wings"},
  "default_path": "legs",
  "guess_step": false,
  "ai_on_answer": false,
  "show_ai_comment": true,
  "canned_ai": {"praise": "What a fun animal!", "question": "What does it eat?"},
  "clues": ["...", "...", "..."],
  "feedback": {"legs": "Great pick!"},
  "creation": null
}
```

`text` and `image_query` can each be a string or an object keyed by path id. `creation` is `{"text": string-or-map, "image_query": string-or-map}` and is allowed on step 6 only.

Validator rules (`content/validate.py` and the backend loader both apply them):

| # | Rule |
| --- | --- |
| V1 | Exactly 6 steps numbered 1 to 6. The file name equals `id`. `next_cards` has 2 to 3 entries. |
| V2 | Every text, chip label, clue, feedback, canned line, creation text and next label is 12 words or fewer. |
| V3 | Exactly 3 clues on every step. |
| V4 | `draw`: 0 to 3 starter chips. `chips`: 2 to 5 chips and exactly one pick. `multi_chips`: `min <= max <= chip count`. `ack`: no chips. |
| V5 | `guess_step: true` means 3 guess chips plus one chip with id `own` and `own_idea: true`. |
| V6 | Exactly one step per topic has `sets_path: true`. Moon: step 2. Sky: step 1. Every path-keyed field in later steps covers **every** path. |
| V7 | A step with `ai_on_answer: true` is followed by a step with `show_ai_comment: true` and a `canned_ai`. |
| V8 | `image_source` is `wikimedia`, `nasa`, `pexels` or `null`. |
| V9 | Chip ids are unique within a step and match `[a-z0-9_]+`. |
| V10 | Every `next_cards` `topic_id` is an existing topic id or `null`. |

Authoring notes for Dev B: the moon topic branches on the first pick in step 2 (legs, no_nose, fur, wings); the sky topic branches on step 1 (sea, paint, air, own). Moon step 1 is a `draw` step with starter chips and `ai_on_answer: true`. The fact table (no air, one sixth gravity, extreme heat and cold, wings need air) is content only. Step 4 on the moon never says "wrong".

---

# Appendix D: Environment variables

| Variable | Default | Used by |
| --- | --- | --- |
| `DATABASE_URL` | none (required) | backend, migrate scripts |
| `CORS_ORIGINS` | `http://localhost:5173` | backend |
| `CONTENT_DIR` | `../content` | backend, prewarm |
| `CARD_BUDGET_S` | `7` | backend |
| `MIN_INK_RATIO` | `0.01` | backend |
| `MAX_DRAWING_BYTES` | `300000` | backend |
| `GEMINI_API_KEY` | empty (canned lines only) | backend |
| `GEMINI_MODEL` | a cheap Flash-class model (pick a current one) | backend |
| `GEMINI_TIMEOUT_S` | `8` | backend |
| `GEMINI_MAX_PER_SESSION` | `6` | backend |
| `GEMINI_DAILY_CAP` | `300` | backend |
| `AI_CACHE` | `on` | backend |
| `PEXELS_API_KEY` | empty (source skipped) | images |
| `IMAGE_TIMEOUT_S` | `4` | images |
| `IMAGE_CACHE_FILE` | `backend/images/cache.json` | images |
| `LOG_LEVEL` | `info` | backend |