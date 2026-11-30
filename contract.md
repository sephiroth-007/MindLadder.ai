# API Contract (v1, frozen after the first 15-minute sync)

Single interface between `web/`, `backend/` and `content/`.
Rule: add fields only. Never rename or remove. Changes go through the team lead, who edits this file.

Base URL: `VITE_API_URL` (e.g. `http://localhost:8000`). JSON in, JSON out. CORS must allow the web origin.
No auth. Nothing about the child is stored. The server holds all state (step number); the web never sends a step.

---

## 1. POST /sessions
Request: `{ "topic": "moon-animal" | "sky-blue" }`
Response: `{ "session_id": "uuid" }`
Effect: creates the session at step 1, logs `session_started`.
Errors: 400 `unknown_topic`.

## 2. GET /sessions/{id}/card
Returns ONLY the current card. Never future cards. Logs `card_viewed`.

Step card:
```json
{
  "kind": "step",
  "step": 3,
  "total": 6,
  "text": "Is there air on the moon?",
  "input": "chips",
  "chips": ["No", "Yes", "Not sure"],
  "own_idea": true,
  "image_url": null,
  "credit": null,
  "clue_count": 3
}
```
- `text`: 12 words max (backend checks before sending).
- `input`: `"draw"` (canvas only) | `"chips"` (guess chips, plus a My own idea button if `own_idea` is true) | `"none"` (info card, Got it button).
- `chips`: already shuffled by the backend. The web renders them in the order received. Do NOT include "My own idea" in `chips`; the web adds it when `own_idea` is true.
- `image_url` / `credit`: curated source only, or null (web shows a placeholder). Fallback image URL is the backend's job.
- `clue_count`: 0 means no clues on this card. 3 means 3 clue levels exist.

Next cards (after step 6):
```json
{ "kind": "next_cards", "choices": [ { "topic": "sky-blue", "label": "Why are clouds white?", "image_url": null } ] }
```
2 to 3 choices. `topic` must be a valid topic id for POST /sessions (or the web will fail to start it).

Completed (after the child leaves next_cards): `{ "kind": "completed" }`
Errors: 404 `session_not_found`.

## 3. POST /sessions/{id}/answer
Request body, one of:
```json
{ "type": "chip",     "chip": "No" }
{ "type": "own_idea", "ink": 840, "drawing_png": "data:image/png;base64,..." }
{ "type": "drawing",  "ink": 840, "drawing_png": "data:image/png;base64,..." }
{ "type": "continue" }
{ "type": "reveal" }
```
- `chip`: the chip label exactly as sent in the card. The backend maps label to path deterministically. No free text, no AI classification.
- `own_idea` / `drawing`: `ink` is total stroke length in px on a 600x450 canvas. The web already blocks "Done" below 300, but the backend is the real gate: reject if below the threshold (backend owns this number).
- `drawing_png`: 256x192 thumbnail. Used only for the single Gemini call, then discarded. Never written to the database, disk or logs.
- `continue`: only valid on `input: "none"` cards.
- `reveal`: only valid after 3 clues were used on the current step. Moves the flow to the reveal.

Response (success, 200):
```json
{ "ok": true, "praise": "Wow, so creative!", "question": "What made you draw that?" }
```
`praise` and `question` are optional. The backend omits them whenever Gemini is slow, invalid, over the word cap, or over its call cap, and may send a canned line instead. The web never waits on them and the flow never depends on them.

Errors: 400 `invalid_answer` (`{ "error": "invalid_answer", "reason": "not_enough_ink" | "wrong_type" | "unknown_chip" | "clues_not_used" }`), 404 `session_not_found`, 409 `session_completed`.
On success the backend logs `guess_chip_tapped` or `own_idea_submitted`, then advances the step.

## 4. POST /sessions/{id}/clue
Request: empty body `{}`.
Response: `{ "level": 1, "text": "Start with a circle.", "can_reveal": false }`
- Levels 1 to 3. Step does NOT change. Logs `clue_used`.
- `can_reveal` becomes true at level 3. The web then swaps the clue button for Let's find out together.
- After level 3, further calls return level 3 again.
Errors: 404 `session_not_found`, 400 `no_clues_on_this_card`.

## 5. POST /sessions/{id}/fallback
Request: `{}`. Response: `{ "ok": true }`.
Called by the web when it shows the prewritten fallback card after the 8 second timeout. The backend only logs `fallback_card_shown`.
(The web does not call this yet. See "Open items".)

## 6. GET /sessions/{id}/summary
```json
{ "own_ideas": 2, "guesses": 3, "clues_used": 1, "fallbacks": 0, "completed": false }
```
Feeds the Grown-ups dashboard (current session only).

## 7. GET /health
`{ "status": "ok" }`

---

## Events (database `events.type`, exactly these 7)
`session_started`, `card_viewed`, `own_idea_submitted`, `guess_chip_tapped`, `clue_used`, `session_completed`, `fallback_card_shown`.
No event payload may contain a drawing, a name, or a recording.

## Database (owned by data-deploy)
```
sessions(id uuid pk, topic text, step int, created_at, completed_at)
events(id bigserial pk, session_id uuid, type text, card_no int, payload jsonb, created_at)
```

## Content JSON schema (`content/<topic>.json`, owned by data-deploy, read by backend at startup)
```json
{
  "id": "moon-animal",
  "title": "Invent a moon animal",
  "steps": [
    {
      "n": 1,
      "type": "draw | features | test | discover | fix | teach | guess | yes_and | reveal | use_it",
      "input": "draw | chips | none",
      "text": "12 words max",
      "image_query": "astronaut oxygen tank",
      "chips": ["Jumper", "Glider", "Digger"],
      "own_idea": true,
      "clues": ["clue 1", "clue 2", "clue 3"],
      "paths": { "Legs": "legs", "Wings": "wings" },
      "text_by_path": { "legs": "Which animals walk on two legs?" }
    }
  ],
  "next_cards": [ { "topic": "sky-blue", "label": "Why are clouds white?" } ]
}
```
- Exactly 6 steps. Every text field (`text`, each `clues[]`, each `chips[]`, each `text_by_path` value) is 12 words or fewer.
- `paths` maps a chip label to a path key. The path key picks the card text in later steps (`text_by_path`). This is what makes routing deterministic.
- `chips` here do NOT include "My own idea". The `own_idea` flag controls it.

## Open items (decide in the first sync)
1. Ink threshold: backend owns it (suggest 300 to match the web).
2. `POST /sessions/{id}/fallback` is new. The web needs a one-line call to it where it shows the fallback card.
3. `next_cards` topics that have no content file yet (clouds, rainbow): either write the content or remove them from the list. Do not return a topic the backend cannot start.
4. Dashboard across many sessions is out of scope for v1.
