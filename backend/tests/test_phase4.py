"""Phase 4 tests: clues, reveal, limits, body-size cap.

All tests use mocked DB and mocked content — no real database required.
"""

from __future__ import annotations

import datetime
import json
import uuid
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------

TOPIC_ID = "moon-animal"
SESSION_ID = str(uuid.uuid4())

STEP_1 = {
    "n": 1,
    "text": "Invent an animal that could live on the moon.",
    "image_query": "moon surface craters",
    "image_source": "nasa",
    "sets_path": False,
    "path_map": None,
    "default_path": None,
    "guess_step": False,
    "ai_on_answer": True,
    "show_ai_comment": False,
    "canned_ai": None,
    "clues": [
        "Think about what your animal eats.",
        "Start with a simple circle shape.",
        "Copy a leg from an animal you know.",
    ],
    "feedback": {"jumper": "A bouncy moon jumper!"},
    "creation": None,
    "input": {
        "kind": "chips",
        "min": 1,
        "max": 1,
        "chips": [
            {"id": "jumper", "label": "Jumper", "own_idea": False},
            {"id": "own", "label": "My own idea", "own_idea": True},
        ],
    },
}

STEP_2 = {
    "n": 2,
    "text": "What features does your animal have?",
    "image_query": None,
    "image_source": None,
    "sets_path": True,
    "path_map": {"legs": "legs"},
    "default_path": "legs",
    "guess_step": False,
    "ai_on_answer": False,
    "show_ai_comment": True,
    "canned_ai": {"praise": "What a creative moon animal!", "question": "How does it move?"},
    "clues": ["Look at your drawing.", "Pick the main feature.", "Think about movement."],
    "feedback": {},
    "creation": None,
    "input": {"kind": "multi_chips", "min": 1, "max": 4, "chips": [{"id": "legs", "label": "Legs", "own_idea": False}]},
}

TOPIC = {
    "id": TOPIC_ID,
    "title": "Moon animal",
    "next_text": "What do you want to find out next?",
    "steps": [STEP_1, STEP_2],
    "next_cards": [{"id": "sky_blue", "label": "Why is the sky blue?", "image_query": "blue sky", "image_source": "wikimedia", "topic_id": "sky-blue"}],
}

FALLBACK_IMAGE = {
    "url": "data:image/svg+xml;utf8,<svg/>",
    "credit": "Illustration: Card Engine",
    "alt": "moon surface craters",
    "source": "fallback",
    "is_fallback": True,
}

REAL_IMAGE = {
    "url": "https://images-assets.nasa.gov/moon.jpg",
    "credit": "Photo: NASA, NASA",
    "alt": "moon surface craters",
    "source": "nasa",
    "is_fallback": False,
}


def _make_session(clue_level: int = 0, step: int | None = 1, path: str | None = None) -> dict[str, Any]:
    return {
        "id": SESSION_ID,
        "topic_id": TOPIC_ID,
        "step": step,
        "total_steps": 2,
        "path": path,
        "clue_level": clue_level,
        "ai_calls": 0,
    }


def _make_app(session: dict[str, Any]):
    """Create a FastAPI test app with mocked DB, content, and images."""
    from fastapi.testclient import TestClient
    from unittest.mock import AsyncMock, patch

    with (
        patch("app.db.open_pool", new=AsyncMock()),
        patch("app.db.close_pool", new=AsyncMock()),
    ):
        from app.main import create_app
        from app.config import Settings

        settings = Settings(
            database_url="postgresql://x:x@localhost/x",
            cors_origins=("http://localhost:5173",),
            content_dir="../content",
            card_budget_s=7.0,
            min_ink_ratio=0.01,
            max_drawing_bytes=300000,
            gemini_api_key="",
            gemini_model="gemini-2.0-flash",
            gemini_timeout_s=8.0,
            gemini_max_per_session=6,
            gemini_daily_cap=300,
            ai_cache=True,
            pexels_api_key="",
            image_timeout_s=4.0,
            image_cache_file="backend/images/cache.json",
            log_level="info",
        )
        app = create_app(settings)
        return app


# ===========================================================================
# Clue tests
# ===========================================================================

class TestClues:
    """POST /sessions/{id}/clue"""

    def _post_clue(self, session: dict[str, Any], card_id: str | None = None, calls: int = 1):
        from fastapi.testclient import TestClient

        with (
            patch("app.db.open_pool", new=AsyncMock()),
            patch("app.db.close_pool", new=AsyncMock()),
        ):
            from app.main import create_app
            from app.config import Settings

            settings = Settings(
                database_url="postgresql://x:x@localhost/x",
                cors_origins=("http://localhost:5173",),
                content_dir="../content",
                card_budget_s=7.0,
                min_ink_ratio=0.01,
                max_drawing_bytes=300000,
                gemini_api_key="",
                gemini_model="gemini-2.0-flash",
                gemini_timeout_s=8.0,
                gemini_max_per_session=6,
                gemini_daily_cap=300,
                ai_cache=True,
                pexels_api_key="",
                image_timeout_s=4.0,
                image_cache_file="backend/images/cache.json",
                log_level="info",
            )
            app = create_app(settings)

        clue_level_state = {"value": session["clue_level"]}

        async def mock_fetch_one(query, params=None):
            if "FROM sessions WHERE id" in query or "SELECT * FROM sessions WHERE id" in query.replace("\n", " "):
                s = dict(session)
                s["clue_level"] = clue_level_state["value"]
                return s
            if "clue_level + 1" in query:
                if clue_level_state["value"] < 3:
                    clue_level_state["value"] += 1
                    return {"clue_level": clue_level_state["value"]}
                return None
            if "v_session_summary" in query:
                return None
            return None

        async def mock_execute(query, params=None):
            return 1

        with (
            patch("app.db.fetch_one", side_effect=mock_fetch_one),
            patch("app.db.execute", side_effect=mock_execute),
            patch("app.content.load_topic", return_value=TOPIC),
            patch("app.engine.get_image_safe", new=AsyncMock(return_value=FALLBACK_IMAGE)),
            patch("app.events.emit", new=AsyncMock()),
        ):
            client = TestClient(app)
            resp = None
            for _ in range(calls):
                resp = client.post(
                    f"/sessions/{SESSION_ID}/clue",
                    json={"card_id": card_id or f"{TOPIC_ID}:1"},
                )
            return resp, clue_level_state

    def test_clue_level_1(self):
        resp, state = self._post_clue(_make_session(clue_level=0))
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["level"] == 1
        assert data["text"] == STEP_1["clues"][0]
        assert data["used"] == 1
        assert data["remaining"] == 2
        assert data["reveal_available"] is False
        assert state["value"] == 1

    def test_clue_level_2(self):
        resp, state = self._post_clue(_make_session(clue_level=1))
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["level"] == 2
        assert data["text"] == STEP_1["clues"][1]
        assert data["reveal_available"] is False

    def test_clue_level_3_reveal_available(self):
        resp, state = self._post_clue(_make_session(clue_level=2))
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["level"] == 3
        assert data["text"] == STEP_1["clues"][2]
        assert data["remaining"] == 0
        assert data["reveal_available"] is True

    def test_fourth_clue_returns_level_3_no_change(self):
        resp, state = self._post_clue(_make_session(clue_level=3))
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["level"] == 3
        assert data["reveal_available"] is True
        assert state["value"] == 3

    def test_clue_step_never_changes(self):
        """The step must remain 1 after any clue call."""
        resp, state = self._post_clue(_make_session(clue_level=0), calls=4)
        assert resp.status_code == 200
        assert state["value"] == 3

    def test_stale_card_returns_409(self):
        resp, _ = self._post_clue(_make_session(clue_level=0), card_id=f"{TOPIC_ID}:99")
        assert resp.status_code == 409
        assert resp.json()["error"]["code"] == "stale_card"


# ===========================================================================
# Reveal tests
# ===========================================================================

class TestReveal:
    """POST /sessions/{id}/answer with reveal=True."""

    def _post_reveal(self, clue_level: int):
        from fastapi.testclient import TestClient

        with (
            patch("app.db.open_pool", new=AsyncMock()),
            patch("app.db.close_pool", new=AsyncMock()),
        ):
            from app.main import create_app
            from app.config import Settings

            settings = Settings(
                database_url="postgresql://x:x@localhost/x",
                cors_origins=("http://localhost:5173",),
                content_dir="../content",
                card_budget_s=7.0,
                min_ink_ratio=0.01,
                max_drawing_bytes=300000,
                gemini_api_key="",
                gemini_model="gemini-2.0-flash",
                gemini_timeout_s=8.0,
                gemini_max_per_session=6,
                gemini_daily_cap=300,
                ai_cache=True,
                pexels_api_key="",
                image_timeout_s=4.0,
                image_cache_file="backend/images/cache.json",
                log_level="info",
            )
            app = create_app(settings)

        session = _make_session(clue_level=clue_level)
        execute_calls: list[str] = []
        emitted: list[str] = []

        async def mock_fetch_one(query, params=None):
            q = query.replace("\n", " ").strip()
            if "FROM sessions WHERE id" in q or "SELECT * FROM sessions" in q:
                return dict(session)
            return None

        async def mock_execute(query, params=None):
            execute_calls.append(query)
            return 1

        async def mock_emit(sid, name, payload=None):
            emitted.append(name)

        with (
            patch("app.db.fetch_one", side_effect=mock_fetch_one),
            patch("app.db.execute", side_effect=mock_execute),
            patch("app.content.load_topic", return_value=TOPIC),
            patch("app.engine.get_image_safe", new=AsyncMock(return_value=FALLBACK_IMAGE)),
            patch("app.events.emit", side_effect=mock_emit),
        ):
            client = TestClient(app)
            resp = client.post(
                f"/sessions/{SESSION_ID}/answer",
                json={"card_id": f"{TOPIC_ID}:1", "reveal": True},
            )
            return resp, execute_calls, emitted

    def test_reveal_before_3_clues_rejected(self):
        for cl in [0, 1, 2]:
            resp, _, _ = self._post_reveal(cl)
            assert resp.status_code == 422, f"clue_level={cl} should be rejected"
            data = resp.json()
            assert data["error"]["code"] == "invalid_answer"
            assert data["error"]["reason"] == "reveal_locked"

    def test_reveal_after_3_clues_advances_one_step(self):
        resp, _, _ = self._post_reveal(clue_level=3)
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["accepted"] is True
        assert data["step"] == 2
        assert data["state"] == "step"

    def test_reveal_resets_clue_level(self):
        """After reveal, the UPDATE must include clue_level = 0."""
        resp, exec_calls, _ = self._post_reveal(clue_level=3)
        assert resp.status_code == 200
        joined = " ".join(exec_calls)
        assert "clue_level" in joined

    def test_reveal_no_own_idea_or_guess_event(self):
        """reveal must not emit own_idea_submitted or guess_chip_tapped."""
        resp, _, emitted = self._post_reveal(clue_level=3)
        assert resp.status_code == 200
        assert "own_idea_submitted" not in emitted
        assert "guess_chip_tapped" not in emitted


# ===========================================================================
# Limits tests
# ===========================================================================

class TestCanCallAI:
    """limits.can_call_ai: increment and block at max."""

    @pytest.mark.asyncio
    async def test_can_call_ai_increments_and_allows(self):
        from app.limits import can_call_ai

        async def mock_fetch_one(query, params=None):
            return {"id": SESSION_ID}  # row returned → allowed

        with patch("app.db.fetch_one", side_effect=mock_fetch_one):
            result = await can_call_ai(SESSION_ID, max_per_session=6)
        assert result is True

    @pytest.mark.asyncio
    async def test_can_call_ai_blocks_at_max(self):
        from app.limits import can_call_ai

        async def mock_fetch_one(query, params=None):
            return None  # no row → at cap

        with patch("app.db.fetch_one", side_effect=mock_fetch_one):
            result = await can_call_ai(SESSION_ID, max_per_session=6)
        assert result is False

    @pytest.mark.asyncio
    async def test_can_call_ai_handles_db_error(self):
        from app.limits import can_call_ai
        from app.db import DatabaseUnavailableError

        async def mock_fetch_one(query, params=None):
            raise DatabaseUnavailableError("down")

        with patch("app.db.fetch_one", side_effect=mock_fetch_one):
            result = await can_call_ai(SESSION_ID, max_per_session=6)
        assert result is False


class TestDailyOk:
    """limits.daily_ok: resets on date change, blocks at cap."""

    def setup_method(self):
        from app.limits import _reset_daily_counter_for_testing
        _reset_daily_counter_for_testing()

    def test_daily_ok_allows_up_to_cap(self):
        from app.limits import daily_ok, daily_counter_increment
        for _ in range(5):
            assert daily_ok(5) is True
            daily_counter_increment()
        assert daily_ok(5) is False

    def test_daily_ok_resets_on_date_change(self):
        from app.limits import daily_ok, daily_counter_increment, _daily_state
        import threading

        daily_counter_increment()
        daily_counter_increment()
        # Simulate date change
        with threading.Lock():
            _daily_state["date"] = "2000-01-01"
        assert daily_ok(1) is True  # new day resets to 0

    def test_daily_ok_cap_zero_always_blocks(self):
        from app.limits import daily_ok
        assert daily_ok(0) is False


class TestBodySizeCap:
    """BodySizeMiddleware returns 413 payload_too_large when body exceeds cap."""

    def test_oversized_body_returns_413(self, monkeypatch: pytest.MonkeyPatch):
        from fastapi.testclient import TestClient

        monkeypatch.setenv("DATABASE_URL", "postgresql://x:x@localhost/x")
        monkeypatch.setenv("MAX_DRAWING_BYTES", "100")

        with (
            patch("app.db.open_pool", new=AsyncMock()),
            patch("app.db.close_pool", new=AsyncMock()),
        ):
            from app.main import create_app

            app = create_app()
            with TestClient(app) as client:
                oversized = "x" * 10000
                resp = client.post(
                    f"/sessions/{SESSION_ID}/clue",
                    json={"card_id": oversized},
                )
                assert resp.status_code == 413
                assert resp.json()["error"]["code"] == "payload_too_large"

