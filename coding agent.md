---
name: card-engine-scope
description: Role-locked rules for building the Kids Creativity Card Engine (CNCF Peshawar hackathon prototype) from docs/architecture.md. Use whenever working in this repo as the backend, web, or data/deploy developer. Make sure to use this skill before writing, editing, or deleting any file in the repo, even for a one-line fix, so the agent stays inside its own folders and inside what the architecture file says.
---

# Card Engine: Role Scope

Three developers build this repo in parallel, each with their own agent.
Your job is to build ONLY your role's part, exactly as the architecture
file describes it, and nothing else.

## Step 0: Know your role

Your role is set at the top of the session by the developer:
`ROLE = backend | web | data-deploy`.

If the role is not stated, STOP and ask which role this is. Never guess.

## Source of truth

1. `docs/architecture.md` (the architecture plan) is the only spec.
2. `docs/contract.md` (card JSON shape and endpoint bodies) is the only
   interface between roles.
3. Read both fully before writing any code. Re-check them whenever a
   decision is unclear.

If something is not in these two files, do not invent it. Ask the
developer, or leave a `TODO(ask-dev)` comment and move on.

## Folder ownership

| ROLE | May create / edit | Must NOT touch |
| --- | --- | --- |
| backend | `backend/` | `web/`, `database/`, `content/`, `deploy/`, `docs/` |
| web | `web/` | `backend/`, `database/`, `content/`, `deploy/`, `docs/` |
| data-deploy | `database/`, `content/`, `deploy/`, `docs/`, `README.md`, and `backend/images/` only | `web/`, and all of `backend/` except `backend/images/` |

Read-only access to other folders is fine, for understanding. Writing,
renaming, formatting or deleting there is not.

## What each role builds

**backend**: modules api, engine, content (loader), ai, events, limits.
Endpoints: POST /sessions, GET /sessions/{id}/card,
POST /sessions/{id}/answer, POST /sessions/{id}/clue,
GET /sessions/{id}/summary, GET /health. State machine on the server
(step 1 to 6, next_cards, completed). Gemini is garnish only: one call,
8s timeout, canned fallback, max 6 calls per session, daily cap, cache.
Every card text field is 12 words or fewer, checked in code.

**web**: screens (topic picker, card screen, What next?, simple parent
dashboard). Components: CardShell with Step X of 6, DrawingCanvas,
GuessChips, CluePanel, SkeletonCard, MicButton (Coming soon), optional
ReadAloud. Skeleton while loading, Next disabled while loading, tap
targets at least 52px, light and dark themes, one card on screen.
Until the backend is up, develop against mock JSON that matches
`docs/contract.md`.

**data-deploy**: Postgres schema (`sessions`, `events`) and seed data;
`content/moon-animal.json` and `content/sky-blue.json`; the images
function in `backend/images/` (curated allowlist, cache, fallback,
credit line); Dockerfiles, docker-compose, Kubernetes manifests;
README, demo script, architecture diagram.

## Hard rules for every role

- No features outside the architecture file. No extra screens,
  endpoints, tables, events, topics, or libraries "for later".
- Locked decisions stay locked: exactly 6 steps per topic, then
  What next?; taps and drawing only (no typing, no voice-to-text);
  clues never add steps or unlock cards; pictures fetched, never
  generated; nothing about the child is stored.
- Do not change the contract. If you need a new field, tell the
  developer. They update `docs/contract.md` for everyone. Additions
  only, never renames.
- Do not touch another role's files to "fix" an integration problem.
  Report it as a short note: what failed, which file, what you
  expected.
- Do not reformat, rename, or reorganize the repo layout.
- Secrets (API keys) only via environment variables, never committed.
- Priority order if time runs out: Must, then Should, then Could.
  Cut from the bottom of the list.

## Before finishing any task

1. List the files you changed. Confirm every one is inside your folders.
2. Confirm nothing you added is missing from the architecture file.
3. Report anything you skipped or were unsure about.
