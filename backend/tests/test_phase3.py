"""Phase 3 unit tests: answer engine logic (all mocked, no DB)."""

from __future__ import annotations

import base64
import io
import struct
import zlib
from unittest.mock import AsyncMock, patch, MagicMock

import pytest

from app.api.schemas import AnswerRequest
from tests.fixtures.fixture_topic import FIXTURE_TOPIC

SESSION_ID = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"


def _make_png(width: int = 10, height: int = 10, fill: int = 128) -> bytes:
    """Generate a minimal valid PNG with non-transparent pixels."""
    def _chunk(name: bytes, data: bytes) -> bytes:
        c = struct.pack(">I", len(data)) + name + data
        c += struct.pack(">I", zlib.crc32(name + data) & 0xFFFFFFFF)
        return c

    raw_rows = b""
    for _ in range(height):
        raw_rows += b"\x00" + bytes([fill, fill, fill, 255] * width)

    img_data = zlib.compress(raw_rows)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
    png += _chunk(b"IDAT", img_data)
    png += _chunk(b"IEND", b"")
    return png


def _png_b64(fill: int = 128) -> str:
    return base64.b64encode(_make_png(fill=fill)).decode()


def _empty_png_b64() -> str:
    """PNG where all pixels are transparent (alpha=0) → no ink."""
    def _chunk(name: bytes, data: bytes) -> bytes:
        c = struct.pack(">I", len(data)) + name + data
        c += struct.pack(">I", zlib.crc32(name + data) & 0xFFFFFFFF)
        return c

    w, h = 10, 10
    raw_rows = b""
    for _ in range(h):
        raw_rows += b"\x00" + bytes([0, 0, 0, 0] * w)
    img_data = zlib.compress(raw_rows)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
    png += _chunk(b"IDAT", img_data)
    png += _chunk(b"IEND", b"")
    return base64.b64encode(png).decode()


def _session_row(step: int = 1, path: str | None = None, clue_level: int = 0, completed_at=None):
    return {
        "id": SESSION_ID,
        "topic": "test-topic",
        "step": step,
        "path": path,
        "clue_level": clue_level,
        "ai_calls": 0,
        "created_at": None,
        "completed_at": completed_at,
    }


@pytest.fixture(autouse=True)
def mock_topics():
    """Inject fixture topic into the content store."""
    with patch("app.content.loader._topics", {"test-topic": FIXTURE_TOPIC}):
        yield


@pytest.fixture(autouse=True)
def mock_emit():
    with patch("app.engine.answer.emit", new=AsyncMock()):
        yield


@pytest.mark.asyncio
async def test_chip_answer_advances_step():
    advance_row = {"step": 2, "path": "a", "clue_level": 0, "completed_at": None}
    with (
        patch("app.engine.answer.get_session", new=AsyncMock(return_value=_session_row(1))),
        patch("app.engine.answer._atomic_advance", new=AsyncMock(return_value=advance_row)),
        patch("app.db.fetch_one", new=AsyncMock(return_value={"total": 0})),
    ):
        from app.engine.answer import process_answer

        req = AnswerRequest(card_id="test-topic:1", chip_ids=["a"])
        result = await process_answer(SESSION_ID, req)
        assert result["accepted"] is True
        assert result["step"] == 2
        assert result["state"] == "step"


@pytest.mark.asyncio
async def test_wrong_card_id_returns_409():
    with patch(
        "app.engine.answer.get_session", new=AsyncMock(return_value=_session_row(1))
    ):
        from app.engine.answer import process_answer
        from fastapi import HTTPException

        req = AnswerRequest(card_id="test-topic:99")
        with pytest.raises(HTTPException) as exc_info:
            await process_answer(SESSION_ID, req)
        assert exc_info.value.status_code == 409


@pytest.mark.asyncio
async def test_blank_png_returns_no_ink():
    with patch(
        "app.engine.answer.get_session", new=AsyncMock(return_value=_session_row(1))
    ):
        from app.engine.answer import process_answer
        from fastapi import HTTPException

        req = AnswerRequest(card_id="test-topic:1", chip_ids=["own"], drawing_png_base64=_empty_png_b64())
        with pytest.raises(HTTPException) as exc_info:
            await process_answer(SESSION_ID, req)
        assert exc_info.value.status_code == 422
        assert "no_ink" in str(exc_info.value.detail)


@pytest.mark.asyncio
async def test_own_idea_with_valid_drawing():
    advance_row = {"step": 2, "path": "own", "clue_level": 0, "completed_at": None}
    with (
        patch("app.engine.answer.get_session", new=AsyncMock(return_value=_session_row(1))),
        patch("app.engine.answer._atomic_advance", new=AsyncMock(return_value=advance_row)),
        patch("app.db.fetch_one", new=AsyncMock(return_value={"total": 0})),
    ):
        from app.engine.answer import process_answer

        req = AnswerRequest(card_id="test-topic:1", chip_ids=["own"], drawing_png_base64=_png_b64())
        result = await process_answer(SESSION_ID, req)
        assert result["accepted"] is True


@pytest.mark.asyncio
async def test_step6_accepted_sets_completion():
    # Step 6 answer: advance_row returns step=7 and completed_at set
    advance_row = {
        "step": 7,
        "path": "a",
        "clue_level": 0,
        "completed_at": "2026-01-01T00:00:00",
    }
    with (
        patch("app.engine.answer.get_session", new=AsyncMock(return_value=_session_row(6, path="a"))),
        patch("app.engine.answer._atomic_advance", new=AsyncMock(return_value=advance_row)),
        patch("app.db.fetch_one", new=AsyncMock(return_value={"total": 1})),
    ):
        from app.engine.answer import process_answer

        req = AnswerRequest(card_id="test-topic:6", chip_ids=["true_fact"])
        result = await process_answer(SESSION_ID, req)
        assert result["accepted"] is True
        assert result["state"] == "next_cards"
        assert result["step"] is None
        assert result["creation"] is not None


@pytest.mark.asyncio
async def test_reveal_before_3_clues_rejected():
    with patch(
        "app.engine.answer.get_session",
        new=AsyncMock(return_value=_session_row(1, clue_level=2)),
    ):
        from app.engine.answer import process_answer
        from fastapi import HTTPException

        req = AnswerRequest(card_id="test-topic:1", reveal=True)
        with pytest.raises(HTTPException) as exc_info:
            await process_answer(SESSION_ID, req)
        assert "reveal_locked" in str(exc_info.value.detail)


@pytest.mark.asyncio
async def test_reveal_after_3_clues_advances():
    advance_row = {"step": 2, "path": "a", "clue_level": 0, "completed_at": None}
    with (
        patch("app.engine.answer.get_session", new=AsyncMock(return_value=_session_row(1, clue_level=3))),
        patch("app.engine.answer._atomic_advance", new=AsyncMock(return_value=advance_row)),
    ):
        from app.engine.answer import process_answer

        req = AnswerRequest(card_id="test-topic:1", reveal=True)
        result = await process_answer(SESSION_ID, req)
        assert result["accepted"] is True
        assert result["step"] == 2


@pytest.mark.asyncio
async def test_bad_chip_rejected():
    with patch(
        "app.engine.answer.get_session", new=AsyncMock(return_value=_session_row(1))
    ):
        from app.engine.answer import process_answer
        from fastapi import HTTPException

        req = AnswerRequest(card_id="test-topic:1", chip_ids=["not_a_real_chip"])
        with pytest.raises(HTTPException) as exc_info:
            await process_answer(SESSION_ID, req)
        assert exc_info.value.status_code == 422


@pytest.mark.asyncio
async def test_stale_card_on_no_rows():
    """If _atomic_advance returns None → stale_card 409."""
    with (
        patch("app.engine.answer.get_session", new=AsyncMock(return_value=_session_row(1))),
        patch("app.engine.answer._atomic_advance", new=AsyncMock(return_value=None)),
    ):
        from app.engine.answer import process_answer
        from fastapi import HTTPException

        req = AnswerRequest(card_id="test-topic:1", chip_ids=["a"])
        with pytest.raises(HTTPException) as exc_info:
            await process_answer(SESSION_ID, req)
        assert exc_info.value.status_code == 409
