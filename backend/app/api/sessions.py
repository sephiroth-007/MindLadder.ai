"""Sessions router: POST /sessions, GET /sessions/{id}/card, POST /sessions/{id}/answer,
POST /sessions/{id}/clue, GET /sessions/{id}/summary.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app import content, db, events
from app.api.schemas import (
    AnswerRequest,
    AnswerResult,
    Card,
    ClueRequest,
    ClueResult,
    CreateSessionRequest,
    SessionMeta,
    Summary,
)
from app.engine import _prefetch_step_image, assemble_card

logger = logging.getLogger("cardengine.sessions")

router = APIRouter()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _error(status_code: int, code: str, message: str, reason: str | None = None) -> JSONResponse:
    body: dict[str, Any] = {"error": {"code": code, "message": message}}
    if reason is not None:
        body["error"]["reason"] = reason
    return JSONResponse(status_code=status_code, content=body)


async def _get_session(session_id: str) -> dict[str, Any] | None:
    return await db.fetch_one(
        "SELECT * FROM sessions WHERE id = %s", (session_id,)
    )


async def _get_topic(session: dict[str, Any], content_dir: str) -> dict[str, Any] | None:
    try:
        return content.load_topic(session["topic_id"], content_dir)
    except content.ContentError:
        return None


# ---------------------------------------------------------------------------
# POST /sessions
# ---------------------------------------------------------------------------

@router.post("/sessions", response_model=SessionMeta, status_code=201)
async def create_session(body: CreateSessionRequest, request: Request):
    settings = request.app.state.settings
    topic_id = body.topic.strip()

    # Validate topic exists
    try:
        topic = content.load_topic(topic_id, settings.content_dir)
    except content.ContentError:
        return _error(404, "topic_not_found", f"Topic {topic_id!r} not found.")

    session_id = str(uuid.uuid4())
    total = content.total_steps(topic)

    await db.execute(
        """
        INSERT INTO sessions (id, topic_id, step, total_steps, path, clue_level, ai_calls)
        VALUES (%s, %s, 1, %s, NULL, 0, 0)
        """,
        (session_id, topic_id, total),
    )

    # Update topics list on app state
    topics: list[str] = getattr(request.app.state, "topics", [])
    if topic_id not in topics:
        topics.append(topic_id)
        request.app.state.topics = topics

    return SessionMeta(
        session_id=uuid.UUID(session_id),
        topic=topic_id,
        state="step",
        step=1,
        total_steps=total,
    )


# ---------------------------------------------------------------------------
# GET /sessions/{id}/card
# ---------------------------------------------------------------------------

@router.get("/sessions/{session_id}/card", response_model=Card)
async def get_card(session_id: str, request: Request):
    settings = request.app.state.settings

    session = await _get_session(session_id)
    if session is None:
        return _error(404, "session_not_found", "Session not found.")

    topic = await _get_topic(session, settings.content_dir)
    if topic is None:
        return _error(503, "content_unavailable", "Topic content could not be loaded.")

    step_n: int | None = session.get("step")
    is_next_cards = step_n is None
    step = content.get_step(topic, step_n) if step_n is not None else None

    card_data = await assemble_card(
        session=session,
        topic=topic,
        step=step,
        image_timeout_s=settings.image_timeout_s,
        card_budget_s=settings.card_budget_s,
    )

    # Emit fallback event if needed (deduplicated by DB unique index)
    if card_data.get("is_fallback"):
        reason = "timeout" if step_n is not None and card_data.get("image") is None else "image"
        await events.emit(session_id, "fallback_card_shown", {"reason": reason})

    # Prefetch next card's image (fire-and-forget)
    path: str | None = session.get("path")
    if not is_next_cards and step is not None:
        next_step_n = step_n + 1 if step_n is not None else None  # type: ignore[operator]
        # Determine next step considering path
        all_steps = topic.get("steps") or []
        next_step = None
        for s in all_steps:
            if s.get("n") == next_step_n:
                next_step = s
                break
        _prefetch_step_image(next_step, topic, settings.image_timeout_s)

    return Card.model_validate(card_data)


# ---------------------------------------------------------------------------
# POST /sessions/{id}/answer
# ---------------------------------------------------------------------------

@router.post("/sessions/{session_id}/answer", response_model=AnswerResult)
async def post_answer(session_id: str, body: AnswerRequest, request: Request):
    settings = request.app.state.settings

    session = await _get_session(session_id)
    if session is None:
        return _error(404, "session_not_found", "Session not found.")

    topic = await _get_topic(session, settings.content_dir)
    if topic is None:
        return _error(503, "content_unavailable", "Topic content could not be loaded.")

    step_n: int | None = session.get("step")
    if step_n is None:
        return _error(409, "already_complete", "Session is already in next_cards state.")

    step = content.get_step(topic, step_n)
    if step is None:
        return _error(409, "invalid_state", "Current step not found in topic.")

    # Stale card check
    expected_card_id = f"{session['topic_id']}:{step_n}"
    if body.card_id != expected_card_id:
        return _error(409, "stale_card", f"Expected card_id {expected_card_id!r}.")

    clue_level: int = session.get("clue_level") or 0

    # --- reveal: true (D7) ---
    if body.reveal is True:
        if clue_level < 3:
            return _error(422, "invalid_answer", "Reveal is only available after 3 clues.", reason="reveal_locked")

        default_path = step.get("default_path")
        # Advance exactly one step using default_path, reset clue_level
        new_step_n = step_n + 1
        total = content.total_steps(topic)
        if new_step_n > total:
            new_step_n_or_none = None  # type: ignore[assignment]
        else:
            new_step_n_or_none = new_step_n

        await db.execute(
            """
            UPDATE sessions
               SET step = %s, path = %s, clue_level = 0
             WHERE id = %s
            """,
            (new_step_n_or_none, default_path, session_id),
        )
        # No own_idea_submitted or guess_chip_tapped event for reveal

        new_session = await _get_session(session_id)
        new_step = content.get_step(topic, new_step_n) if new_step_n_or_none is not None else None

        # Prefetch next card
        _prefetch_step_image(new_step, topic, settings.image_timeout_s)

        return AnswerResult(
            accepted=True,
            state="step" if new_step_n_or_none is not None else "next_cards",
            step=new_step_n_or_none,
            feedback=None,
            creation=None,
            next_topic=None,
        )

    # --- Normal answer ---
    chip_ids: list[str] = body.chip_ids or []
    input_data = step.get("input") or {}
    kind = input_data.get("kind", "ack")

    # Determine if own idea
    own_idea = False
    tapped_guess = False
    if kind in ("chips", "multi_chips"):
        chip_defs = {c["id"]: c for c in (input_data.get("chips") or [])}
        for cid in chip_ids:
            chip = chip_defs.get(cid)
            if chip and chip.get("own_idea"):
                own_idea = True
            elif chip:
                tapped_guess = True

    if own_idea:
        await events.emit(session_id, "own_idea_submitted")
    if tapped_guess:
        await events.emit(session_id, "guess_chip_tapped")

    # Determine feedback
    feedback: str | None = None
    feedback_map = step.get("feedback") or {}
    if chip_ids and feedback_map:
        # Use first chip_id that has feedback
        for cid in chip_ids:
            if cid in feedback_map:
                feedback = feedback_map[cid]
                break

    # Determine path and next step
    sets_path = step.get("sets_path", False)
    path_map = step.get("path_map") or {}
    new_path = session.get("path")

    if sets_path and chip_ids:
        # Use first chip that has a path mapping
        for cid in chip_ids:
            if cid in path_map:
                new_path = path_map[cid]
                break
        else:
            new_path = step.get("default_path") or new_path

    # Advance step
    total = content.total_steps(topic)
    new_step_n = step_n + 1
    if new_step_n > total:
        new_step_n_or_none = None
    else:
        new_step_n_or_none = new_step_n

    await db.execute(
        """
        UPDATE sessions
           SET step = %s, path = %s, clue_level = 0
         WHERE id = %s
        """,
        (new_step_n_or_none, new_path, session_id),
    )

    # Build creation if this is the final step
    creation = None
    if new_step_n_or_none is None:
        creation_data = step.get("creation")
        if creation_data:
            text_map = creation_data.get("text") or {}
            path_key = new_path or ""
            creation_text = text_map.get(path_key) or (list(text_map.values())[0] if text_map else "")
            creation_q = creation_data.get("image_query")
            creation_src = creation_data.get("image_source")
            # Fetch creation image (best-effort within budget)
            creation_image = None
            if creation_q:
                img_result = await asyncio.wait_for(
                    asyncio.ensure_future(
                        # get_image_safe always returns
                        __import__("app.engine", fromlist=["get_image_safe"]).get_image_safe(
                            creation_q, creation_src, settings.image_timeout_s
                        )
                    ),
                    timeout=settings.card_budget_s,
                )
                from app.engine import _image_out
                creation_image = _image_out(img_result) if img_result else None
            if creation_text:
                from app.api.schemas import CreationOut, ImageOut
                creation = CreationOut(
                    text=creation_text,
                    image=ImageOut(**creation_image) if creation_image else None,
                )

    # Prefetch next card's image
    new_step = content.get_step(topic, new_step_n) if new_step_n_or_none is not None else None
    _prefetch_step_image(new_step, topic, settings.image_timeout_s)

    return AnswerResult(
        accepted=True,
        state="step" if new_step_n_or_none is not None else "next_cards",
        step=new_step_n_or_none,
        feedback=feedback,
        creation=creation,
        next_topic=None,
    )


# ---------------------------------------------------------------------------
# POST /sessions/{id}/clue
# ---------------------------------------------------------------------------

@router.post("/sessions/{session_id}/clue", response_model=ClueResult)
async def post_clue(session_id: str, body: ClueRequest, request: Request):
    settings = request.app.state.settings

    session = await _get_session(session_id)
    if session is None:
        return _error(404, "session_not_found", "Session not found.")

    topic = await _get_topic(session, settings.content_dir)
    if topic is None:
        return _error(503, "content_unavailable", "Topic content could not be loaded.")

    step_n: int | None = session.get("step")
    if step_n is None:
        return _error(409, "already_complete", "No clues in next_cards state.")

    step = content.get_step(topic, step_n)
    if step is None:
        return _error(409, "invalid_state", "Current step not found in topic.")

    # Stale card check
    expected_card_id = f"{session['topic_id']}:{step_n}"
    if body.card_id != expected_card_id:
        return _error(409, "stale_card", f"Expected card_id {expected_card_id!r}.")

    # No clues on this step
    if not content.has_clues(step):
        return _error(400, "no_clues_on_this_card", "This card has no clues.")

    clue_level: int = session.get("clue_level") or 0

    if clue_level < 3:
        # Atomic increment — only if clue_level < 3
        updated = await db.fetch_one(
            """
            UPDATE sessions
               SET clue_level = clue_level + 1
             WHERE id = %s AND clue_level < 3
            RETURNING clue_level
            """,
            (session_id,),
        )
        if updated is not None:
            new_level = updated["clue_level"]
            await events.emit(session_id, "clue_used", {"level": new_level})
        else:
            # Race: another request already bumped to 3
            new_level = 3
    else:
        # Already at max — return level 3 clue again, no change
        new_level = 3

    clue_text = content.get_clue_text(step, new_level) or ""

    return ClueResult(
        level=new_level,
        text=clue_text,
        used=new_level,
        remaining=max(0, 3 - new_level),
        reveal_available=(new_level == 3),
    )


# ---------------------------------------------------------------------------
# GET /sessions/{id}/summary
# ---------------------------------------------------------------------------

@router.get("/sessions/{session_id}/summary", response_model=Summary)
async def get_summary(session_id: str, request: Request):
    row = await db.fetch_one(
        "SELECT * FROM v_session_summary WHERE session_id = %s",
        (session_id,),
    )
    if row is None:
        # Try bare sessions table
        session = await _get_session(session_id)
        if session is None:
            return _error(404, "session_not_found", "Session not found.")
        # Build minimal summary
        return Summary(
            session_id=uuid.UUID(session_id),
            topic=session["topic_id"],
            steps_done=0,
            completed=session.get("step") is None,
            own_ideas=0,
            guesses_tapped=0,
            clues_used=0,
            fallbacks=0,
        )

    return Summary(
        session_id=uuid.UUID(str(row["session_id"])),
        topic=row["topic_id"],
        steps_done=row["steps_done"],
        completed=row["completed"],
        own_ideas=row["own_ideas"],
        guesses_tapped=row["guesses_tapped"],
        clues_used=row["clues_used"],
        fallbacks=row["fallbacks"],
    )

