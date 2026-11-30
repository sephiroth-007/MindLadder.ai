"""Event emitter: emit(session_id, type, card_no, payload) with ON CONFLICT DO NOTHING."""

from __future__ import annotations

import logging
from typing import Any

from app import db

logger = logging.getLogger("cardengine.events")

# Allowed event types (Appendix A.5)
VALID_TYPES = {
    "session_started",
    "card_viewed",
    "own_idea_submitted",
    "guess_chip_tapped",
    "clue_used",
    "session_completed",
    "fallback_card_shown",
}


async def emit(
    session_id: str,
    event_type: str,
    card_no: int | None,
    payload: dict[str, Any] | None = None,
) -> None:
    """
    Insert an event row. Uses ON CONFLICT DO NOTHING so card_viewed and
    fallback_card_shown are naturally deduplicated by the unique indexes.
    Never stores drawings, names, or recordings.
    """
    if event_type not in VALID_TYPES:
        logger.warning("Unknown event type %r — not emitted", event_type)
        return

    safe_payload = payload or {}
    # Safety: never log or store a drawing
    safe_payload.pop("drawing_png_base64", None)
    safe_payload.pop("drawing_png", None)

    try:
        import json as _json

        await db.execute(
            """
            INSERT INTO events (session_id, type, card_no, payload)
            VALUES (%s, %s, %s, %s::jsonb)
            ON CONFLICT DO NOTHING
            """,
            (session_id, event_type, card_no, _json.dumps(safe_payload)),
        )
    except db.DatabaseUnavailableError:
        # Events are best-effort; never crash the response for a failed event write.
        logger.warning("Failed to emit event %r for session %s", event_type, session_id)
