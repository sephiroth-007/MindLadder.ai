"""Events: emit structured session events to the database (Appendix A.5).

Each event row: session_id UUID, name TEXT, payload JSONB.
Allowed payload keys per event name (from Appendix A.5):
  clue_used         → {level: int}
  own_idea_submitted → {}
  guess_chip_tapped  → {}
  fallback_card_shown → {reason: "image" | "timeout" | "ai"}

The `ON CONFLICT DO NOTHING` on a unique index on (session_id, name, payload::text)
deduplicates fallback_card_shown so a refresh does not add a second row.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from app import db

logger = logging.getLogger("cardengine.events")

# Allowed payload keys per event name (exhaustive; rejects unknowns at emit time).
_ALLOWED_KEYS: dict[str, frozenset[str]] = {
    "clue_used": frozenset({"level"}),
    "own_idea_submitted": frozenset(),
    "guess_chip_tapped": frozenset(),
    "fallback_card_shown": frozenset({"reason"}),
}


async def emit(
    session_id: str,
    name: str,
    payload: dict[str, Any] | None = None,
) -> None:
    """Insert one event row.  Swallows DB errors so callers never fail because of events."""
    if name not in _ALLOWED_KEYS:
        logger.warning("Unknown event name %r — not emitted", name)
        return
    safe_payload: dict[str, Any] = {}
    if payload:
        allowed = _ALLOWED_KEYS[name]
        safe_payload = {k: v for k, v in payload.items() if k in allowed}

    try:
        await db.execute(
            """
            INSERT INTO events (session_id, name, payload)
            VALUES (%s, %s, %s)
            ON CONFLICT DO NOTHING
            """,
            (session_id, name, json.dumps(safe_payload)),
        )
    except db.DatabaseUnavailableError:
        logger.warning("Failed to emit event %r for session %s", name, session_id)
