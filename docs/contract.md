# API Contract (v1, frozen)

Single interface between `web/`, `backend/` and `content/`.
Rule: add fields only. Never rename or remove. Changes go through the team lead, who edits this file.

Base URL: `VITE_API_URL` (e.g. `http://localhost:8000`). JSON in, JSON out. CORS must allow `CORS_ORIGINS` (default `http://localhost:5173`).
No auth. Nothing about the child is stored. The server holds all state (step number); the web never sends a step.

---

## 1. Endpoints

| Method and path | Request | Response |
| --- | --- | --- |
| `POST /sessions` | `{"topic": "moon-animal"}` | 201 session meta |
| `GET /sessions/{id}/card` | none | card |
| `POST /sessions/{id}/answer` | answer body | answer result |
| `POST /sessions/{id}/clue` | `{"card_id": "..."}` | clue result |
| `GET /sessions/{id}/summary` | none | summary |
| `GET /health` | none | health |

## 2. Shapes (examples are used by tests)

### Session meta (`POST /sessions`)
```json
{"session_id": "5f1c9a52-8a4e-4a2a-9e0b-2d1d6a9c1b11", "topic": "moon-animal", "state": "step", "step": 1, "total_steps": 6}
```

### Card (`GET /sessions/{id}/card`)
`state` is `"step"` or `"next_cards"`; `step` is `null` for `next_cards`:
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

- `input.kind` is one of `draw`, `chips`, `multi_chips`, `ack`.
- `image` may be `null`.
- `ai_comment` is `{"praise": "...", "question": "..."}` or `null`.
- When `state` is `next_cards`: `card_id` is `{topic}:next`, `input` is `null`, and `next_cards` is `[{"id": "...", "label": "...", "image": {...}|null, "topic_id": "moon-animal"|null}]`.

### Answer body (`POST /sessions/{id}/answer`)
`extra` fields are rejected (`extra="forbid"`):
```json
{"card_id": "sky-blue:1", "chip_ids": ["own"], "drawing_png_base64": "iVBORw0KGgo...", "reveal": false}
```
All fields except `card_id` are optional. `drawing_png_base64` is a PNG of at most 300 KB.

### Answer result
```json
{"accepted": true, "state": "step", "step": 2, "feedback": "The sea and sky do look alike!", "creation": null, "next_topic": null}
```
- `creation` is `{"text": "...", "image": {...}|null}` or `null`.
- `next_topic` is only set when answering a What next? card.

### Clue result (`POST /sessions/{id}/clue`)
```json
{"level": 1, "text": "Think about a glass of air.", "used": 1, "remaining": 2, "reveal_available": false}
```

### Summary (`GET /sessions/{id}/summary`)
```json
{"session_id": "5f1c9a52-8a4e-4a2a-9e0b-2d1d6a9c1b11", "topic": "moon-animal", "steps_done": 6, "completed": true, "own_ideas": 2, "guesses_tapped": 1, "clues_used": 1, "fallbacks": 0}
```

### Health (`GET /health`)
```json
{"status": "ok", "db": "ok", "topics": ["moon-animal", "sky-blue"], "gemini_configured": true}
```

## 3. Errors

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

## 4. Images function (`backend/images/__init__.py`)

```python
async def get_image(query: str, source: str | None = None, timeout_s: float | None = None) -> dict:
    """Never raises. Always returns within timeout_s.
    {"url": str, "credit": str, "alt": str,
     "source": "wikimedia" | "nasa" | "pexels" | "cache" | "fallback",
     "is_fallback": bool}"""
```

## 5. Events (`events.type`)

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

<!-- TODO(ask-dev): Root contract.md exists alongside this file and uses an older/web shape (`kind` instead of `state`, `type` instead of `card_id`/`chip_ids`, and lists `POST /sessions/{id}/fallback`). Confirm whether web/ will update to docs/contract.md (Appendix A) or if POST /sessions/{id}/fallback should be added. -->

