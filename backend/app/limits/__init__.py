"""Limits: request-body cap middleware, per-session AI counter, daily AI cap (D9).

D9: backend runs as 1 replica, so the daily cap is an in-process counter only.
"""

from __future__ import annotations

import datetime
import logging
import threading
from typing import Any

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app import db

logger = logging.getLogger("cardengine.limits")

# ---------------------------------------------------------------------------
# Daily AI cap — in-process counter (D9: single replica)
# ---------------------------------------------------------------------------
_lock = threading.Lock()
_daily_state: dict[str, Any] = {"date": "", "count": 0}


def _utc_date_str() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")


def daily_ok(daily_cap: int) -> bool:
    """Return True if another AI call is allowed today, WITHOUT incrementing the counter.

    Call ``daily_counter_increment()`` only after ``can_call_ai`` succeeds.
    """
    today = _utc_date_str()
    with _lock:
        if _daily_state["date"] != today:
            _daily_state["date"] = today
            _daily_state["count"] = 0
        return _daily_state["count"] < daily_cap


def daily_counter_increment() -> None:
    """Increment the in-process daily counter (call only after a successful AI call)."""
    today = _utc_date_str()
    with _lock:
        if _daily_state["date"] != today:
            _daily_state["date"] = today
            _daily_state["count"] = 0
        _daily_state["count"] += 1


def _reset_daily_counter_for_testing() -> None:
    """Reset the daily counter. For tests only."""
    with _lock:
        _daily_state["date"] = ""
        _daily_state["count"] = 0


# ---------------------------------------------------------------------------
# Per-session AI counter
# ---------------------------------------------------------------------------

async def can_call_ai(session_id: str, max_per_session: int) -> bool:
    """Atomically increment ai_calls and return True if the session budget allows it.

    Uses: UPDATE … SET ai_calls = ai_calls + 1 WHERE id = $id AND ai_calls < max RETURNING id
    Returns False if the session is at its cap or the DB is unavailable.
    """
    try:
        row = await db.fetch_one(
            """
            UPDATE sessions
               SET ai_calls = ai_calls + 1
             WHERE id = %s AND ai_calls < %s
            RETURNING id
            """,
            (session_id, max_per_session),
        )
        return row is not None
    except db.DatabaseUnavailableError:
        logger.warning("can_call_ai: DB unavailable for session %s", session_id)
        return False


# ---------------------------------------------------------------------------
# Request-body size cap middleware (Phase 4, plan line 269)
# ---------------------------------------------------------------------------

_MAX_OVERHEAD = 4096  # bytes overhead on top of MAX_DRAWING_BYTES


class BodySizeMiddleware:
    """Pure ASGI middleware: return 413 payload_too_large when request body exceeds cap."""

    def __init__(self, app: ASGIApp, max_bytes: int) -> None:
        self.app = app
        self.max_bytes = max_bytes + _MAX_OVERHEAD

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        # Fast-path check on Content-Length header
        for header_name, header_value in scope.get("headers", ()):
            if header_name.lower() == b"content-length":
                try:
                    if int(header_value) > self.max_bytes:
                        resp = JSONResponse(
                            status_code=413,
                            content={
                                "error": {
                                    "code": "payload_too_large",
                                    "message": "Request body too large.",
                                }
                            },
                        )
                        await resp(scope, receive, send)
                        return
                except ValueError:
                    pass

        total_bytes = 0
        too_large = False

        async def capped_receive() -> Message:
            nonlocal total_bytes, too_large
            message = await receive()
            if message["type"] == "http.request":
                total_bytes += len(message.get("body", b""))
                if total_bytes > self.max_bytes:
                    too_large = True
                    raise _PayloadTooLargeError()
            return message

        try:
            await self.app(scope, capped_receive, send)
        except _PayloadTooLargeError:
            resp = JSONResponse(
                status_code=413,
                content={
                    "error": {
                        "code": "payload_too_large",
                        "message": "Request body too large.",
                    }
                },
            )
            await resp(scope, receive, send)


class _PayloadTooLargeError(Exception):
    pass
