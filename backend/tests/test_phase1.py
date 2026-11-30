"""Phase 1 unit tests: config, /health (mocked DB), error shapes, Appendix A.2 schemas."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import httpx
import pytest

from app import db
from app.api.schemas import (
    AnswerRequest,
    AnswerResult,
    Card,
    ClueRequest,
    ClueResult,
    CreateSessionRequest,
    ErrorResponse,
    Health,
    SessionMeta,
    Summary,
)
from app.config import ConfigError, load_settings
from app.main import create_app


def test_config_requires_database_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(ConfigError, match="DATABASE_URL"):
        load_settings()


def test_config_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql://card:card@localhost:5432/cardengine")
    for var in (
        "CORS_ORIGINS", "CONTENT_DIR", "CARD_BUDGET_S", "MIN_INK_RATIO",
        "MAX_DRAWING_BYTES", "GEMINI_API_KEY", "GEMINI_MODEL", "GEMINI_TIMEOUT_S",
        "GEMINI_MAX_PER_SESSION", "GEMINI_DAILY_CAP", "AI_CACHE", "PEXELS_API_KEY",
        "IMAGE_TIMEOUT_S", "IMAGE_CACHE_FILE", "LOG_LEVEL",
    ):
        monkeypatch.delenv(var, raising=False)
    s = load_settings()
    assert s.database_url == "postgresql://card:card@localhost:5432/cardengine"
    assert s.cors_origins == ("http://localhost:5173",)
    assert s.content_dir == "../content"
    assert s.card_budget_s == 7.0
    assert s.min_ink_ratio == 0.01
    assert s.max_drawing_bytes == 300000
    assert s.gemini_api_key == ""
    assert s.gemini_timeout_s == 8.0
    assert s.gemini_max_per_session == 6
    assert s.gemini_daily_cap == 300
    assert s.ai_cache is True
    assert s.pexels_api_key == ""
    assert s.image_timeout_s == 4.0
    assert s.image_cache_file == "backend/images/cache.json"
    assert s.log_level == "info"


async def test_health_db_up(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql://card:card@localhost:5432/cardengine")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with (
        patch("app.db.open_pool", new=AsyncMock()),
        patch("app.db.close_pool", new=AsyncMock()),
        patch("app.db.check_db", new=AsyncMock(return_value=True)),
        patch("app.content.loader.init_content"),
        patch("app.content.loader.get_topics", return_value={}),
    ):
        app = create_app()
        async with app.router.lifespan_context(app):
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
                resp = await client.get("/health")
                assert resp.status_code == 200
                data = resp.json()
                assert data["status"] == "ok"
                assert data["db"] == "ok"
                Health.model_validate(data)


async def test_health_db_down(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql://card:card@localhost:5432/cardengine")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    with (
        patch("app.db.open_pool", new=AsyncMock()),
        patch("app.db.close_pool", new=AsyncMock()),
        patch("app.db.check_db", new=AsyncMock(return_value=False)),
        patch("app.content.loader.init_content"),
        patch("app.content.loader.get_topics", return_value={}),
    ):
        app = create_app()
        async with app.router.lifespan_context(app):
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
                resp = await client.get("/health")
                assert resp.status_code == 503
                data = resp.json()
                assert data["status"] == "degraded"
                assert data["db"] == "unavailable"


def test_request_bodies_forbid_extra_fields() -> None:
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        CreateSessionRequest.model_validate({"topic": "moon-animal", "extra": 1})
    with pytest.raises(ValidationError):
        AnswerRequest.model_validate({"card_id": "sky-blue:1", "extra": True})
    with pytest.raises(ValidationError):
        ClueRequest.model_validate({"card_id": "sky-blue:1", "extra": "x"})


def test_appendix_a2_examples_parse() -> None:
    SessionMeta.model_validate({
        "session_id": "5f1c9a52-8a4e-4a2a-9e0b-2d1d6a9c1b11",
        "topic": "moon-animal", "state": "step", "step": 1, "total_steps": 6,
    })
    Card.model_validate({
        "session_id": "5f1c9a52-8a4e-4a2a-9e0b-2d1d6a9c1b11",
        "topic": "sky-blue", "state": "step", "step": 1, "total_steps": 6,
        "card_id": "sky-blue:1", "text": "Why do you think the sky is blue?",
        "image": {"url": "https://upload.wikimedia.org/x.jpg", "credit": "P: A", "alt": "Sky"},
        "input": {"kind": "chips", "min": 1, "max": 1, "chips": [
            {"id": "air", "label": "The air", "own_idea": False},
            {"id": "own", "label": "My own idea", "own_idea": True},
        ]},
        "clues": {"available": 3, "used": 0, "reveal_available": False},
        "ai_comment": None, "is_fallback": False, "next_cards": None,
    })
    AnswerResult.model_validate({
        "accepted": True, "state": "step", "step": 2,
        "feedback": "Great!", "creation": None, "next_topic": None,
    })
    ClueResult.model_validate({
        "level": 1, "text": "Think.", "used": 1, "remaining": 2, "reveal_available": False,
    })
    Summary.model_validate({
        "session_id": "5f1c9a52-8a4e-4a2a-9e0b-2d1d6a9c1b11",
        "topic": "moon-animal", "steps_done": 6, "completed": True,
        "own_ideas": 2, "guesses_tapped": 1, "clues_used": 1, "fallbacks": 0,
    })
    Health.model_validate({
        "status": "ok", "db": "ok",
        "topics": ["moon-animal", "sky-blue"], "gemini_configured": True,
    })
