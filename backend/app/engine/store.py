"""Session store: create_session, get_session backed by the DB pool.

All writes use plain SQL (D1). No ORM.
"""

from __future__ import annotations

import uuid
from typing import Any

from app import db


async def create_session(topic: str) -> dict[str, Any]:
    """Insert a new session and return the row."""
    session_id = str(uuid.uuid4())
    row = await db.fetch_one(
        """
        INSERT INTO sessions (id, topic, step, path, clue_level, ai_calls)
        VALUES (%s, %s, 1, NULL, 0, 0)
        RETURNING id, topic, step, path, clue_level, ai_calls, created_at, completed_at
        """,
        (session_id, topic),
    )
    if row is None:
        raise RuntimeError("Session insert returned no row.")
    return row


async def get_session(session_id: str) -> dict[str, Any]:
    """Fetch a session by id. Raises HTTPException 404 if not found."""
    from fastapi import HTTPException, status

    row = await db.fetch_one(
        """
        SELECT id, topic, step, path, clue_level, ai_calls, created_at, completed_at
        FROM sessions
        WHERE id = %s
        """,
        (session_id,),
    )
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": {"code": "session_not_found", "message": "Session not found."}},
        )
    return row
