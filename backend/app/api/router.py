"""API router: POST /sessions, GET /sessions/{id}/card (Phase 2)."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import JSONResponse

from app.api.schemas import (
    AnswerRequest,
    AnswerResult,
    Card,
    CardInput,
    ChipOut,
    ClueRequest,
    ClueResult,
    CluesInfo,
    CreateSessionRequest,
    NextCardChoice,
    SessionMeta,
    Summary,
)
from app.content.loader import (
    build_card_input,
    get_topic,
    get_topics,
    resolve,
)
from app.engine import store as session_store
from app.events.emitter import emit
from app.main import error_response

router = APIRouter()
logger = logging.getLogger("cardengine.api")

TOTAL_STEPS = 6


# ---------------------------------------------------------------------------
# POST /sessions
# ---------------------------------------------------------------------------


@router.post("/sessions", status_code=status.HTTP_201_CREATED)
async def create_session(body: CreateSessionRequest) -> dict:
    topic = body.topic
    if get_topic(topic) is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error": {"code": "topic_unknown", "message": f"Unknown topic: {topic!r}"}},
        )
    row = await session_store.create_session(topic)
    session_id = str(row["id"])
    await emit(session_id, "session_started", None, {"topic": topic})
    return {
        "session_id": session_id,
        "topic": topic,
        "state": "step",
        "step": 1,
        "total_steps": TOTAL_STEPS,
    }


# ---------------------------------------------------------------------------
# GET /sessions/{id}/card
# ---------------------------------------------------------------------------


@router.get("/sessions/{session_id}/card")
async def get_card(session_id: str) -> dict:
    row = await session_store.get_session(session_id)
    topic_id: str = row["topic"]
    step: int = row["step"]
    path: str | None = row["path"]
    clue_level: int = row["clue_level"]

    topic_data = get_topic(topic_id)
    if topic_data is None:
        raise HTTPException(status_code=500, detail="Content not found for topic")

    # --- next_cards state (step 7) ---
    if step == 7:
        card_id = f"{topic_id}:next"
        next_text = topic_data.get("next_text", "What do you want to find out next?")
        next_cards_data = topic_data.get("next_cards", [])
        choices = [
            NextCardChoice(
                id=nc["id"],
                label=nc["label"],
                image=None,  # images added in Phase 5
                topic_id=nc.get("topic_id"),
            )
            for nc in next_cards_data
        ]
        # emit card_viewed (once — deduped by DB unique index)
        await emit(session_id, "card_viewed", 7, {"topic": topic_id, "card_id": card_id})
        return Card(
            session_id=session_id,  # type: ignore[arg-type]
            topic=topic_id,
            state="next_cards",
            step=None,
            total_steps=TOTAL_STEPS,
            card_id=card_id,
            text=next_text,
            image=None,
            input=None,
            clues=CluesInfo(available=0, used=0, reveal_available=False),
            ai_comment=None,
            is_fallback=False,
            next_cards=choices,
        ).model_dump()

    # --- regular step ---
    steps = topic_data["steps"]
    step_data = steps[step - 1]  # steps indexed 1-6
    card_id = f"{topic_id}:{step}"

    text = resolve(step_data.get("text"), path) or ""
    card_input_dict = build_card_input(step_data, session_id, step)
    card_input = CardInput(**card_input_dict) if card_input_dict else None

    clues_available = len(step_data.get("clues") or [])
    clues_info = CluesInfo(
        available=clues_available,
        used=clue_level,
        reveal_available=(clue_level >= 3),
    )

    # emit card_viewed (once — deduped)
    await emit(session_id, "card_viewed", step, {"topic": topic_id, "card_id": card_id})

    return Card(
        session_id=session_id,  # type: ignore[arg-type]
        topic=topic_id,
        state="step",
        step=step,
        total_steps=TOTAL_STEPS,
        card_id=card_id,
        text=text,
        image=None,  # Phase 5
        input=card_input,
        clues=clues_info,
        ai_comment=None,  # Phase 6
        is_fallback=False,
        next_cards=None,
    ).model_dump()


# ---------------------------------------------------------------------------
# POST /sessions/{id}/answer  (Phase 3)
# ---------------------------------------------------------------------------


@router.post("/sessions/{session_id}/answer")
async def post_answer(session_id: str, body: AnswerRequest) -> dict:
    from app.engine.answer import process_answer

    return await process_answer(session_id, body)


# ---------------------------------------------------------------------------
# POST /sessions/{id}/clue  (Phase 4 — stub for now)
# ---------------------------------------------------------------------------


@router.post("/sessions/{session_id}/clue")
async def post_clue(session_id: str, body: ClueRequest) -> dict:
    from app import db as _db

    row = await session_store.get_session(session_id)
    topic_id, step, level = row["topic"], row["step"], row["clue_level"]
    if step == 7 or row.get("completed_at") is not None:
        raise HTTPException(status_code=409, detail={"error": {"code": "session_completed", "message": "Session already completed."}})
    if body.card_id != f"{topic_id}:{step}":
        raise HTTPException(status_code=409, detail={"error": {"code": "stale_card", "message": "Card id does not match current card."}})
    clues = (get_topic(topic_id)["steps"][step - 1].get("clues") or [])
    if not clues or level >= min(3, len(clues)):
        raise HTTPException(status_code=422, detail={"error": {"code": "invalid_answer", "message": "No more clues.", "reason": "clues_exhausted"}})
    upd = await _db.fetch_one(
        "UPDATE sessions SET clue_level = clue_level + 1 WHERE id = %s AND clue_level = %s RETURNING clue_level",
        (session_id, level),
    )
    if upd is None:
        raise HTTPException(status_code=409, detail={"error": {"code": "stale_card", "message": "Clue already taken."}})
    new = upd["clue_level"]
    await emit(session_id, "clue_used", step, {"level": new})
    return {"level": new, "text": clues[new - 1], "used": new, "remaining": 3 - new, "reveal_available": new >= 3}


@router.post("/sessions/{session_id}/fallback")
async def post_fallback(session_id: str, body: dict | None = None) -> dict:
    row = await session_store.get_session(session_id)
    reason = (body or {}).get("reason", "timeout")
    if reason not in ("image", "timeout", "ai"):
        reason = "timeout"
    await emit(session_id, "fallback_card_shown", row["step"], {"reason": reason})
    return {"ok": True}


# ---------------------------------------------------------------------------
# GET /sessions/{id}/summary  (Phase 3)
# ---------------------------------------------------------------------------


@router.get("/sessions/{session_id}/summary")
async def get_summary(session_id: str) -> dict:
    from app import db as _db

    # Verify session exists
    await session_store.get_session(session_id)
    row = await _db.fetch_one(
        "SELECT * FROM v_session_summary WHERE session_id = %s",
        (session_id,),
    )
    if row is None:
        # View might not exist yet — return zeros
        sess = await session_store.get_session(session_id)
        return Summary(
            session_id=session_id,  # type: ignore[arg-type]
            topic=sess["topic"],
            steps_done=max(0, sess["step"] - 1),
            completed=sess["completed_at"] is not None,
            own_ideas=0,
            guesses_tapped=0,
            clues_used=0,
            fallbacks=0,
        ).model_dump()
    return Summary(
        session_id=row["session_id"],
        topic=row["topic"],
        steps_done=row["steps_done"],
        completed=bool(row["completed"]),
        own_ideas=row["own_ideas"],
        guesses_tapped=row["guesses_tapped"],
        clues_used=row["clues_used"],
        fallbacks=row["fallbacks"],
    ).model_dump()
