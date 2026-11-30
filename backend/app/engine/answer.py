"""Answer engine: validates and processes POST /sessions/{id}/answer (Phase 3)."""

from __future__ import annotations

import base64
import logging
from typing import Any

from fastapi import HTTPException, status

from app import db
from app.api.schemas import AnswerRequest, AnswerResult, CreationOut
from app.content.loader import get_topic, resolve
from app.engine.store import get_session
from app.events.emitter import emit

logger = logging.getLogger("cardengine.engine")

TOTAL_STEPS = 6
# Ink threshold (D5 / open item 1): owned by backend
MIN_INK_RATIO = 0.01  # overridden by config at startup; used here as compile-time default


def _invalid(reason: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        detail={"error": {"code": "invalid_answer", "message": "Invalid answer.", "reason": reason}},
    )


def _stale() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail={"error": {"code": "stale_card", "message": "Card id does not match current card or answer already processed."}},
    )


def _validate_drawing(b64: str | None, settings_max_bytes: int, settings_min_ratio: float) -> None:
    """Validate PNG drawing: decodes, is PNG, within size, has enough ink."""
    if not b64:
        raise _invalid("missing_drawing")
    try:
        raw = base64.b64decode(b64, validate=True)
    except Exception:
        raise _invalid("bad_drawing")
    if len(raw) > settings_max_bytes:
        raise _invalid("bad_drawing")
    if not raw.startswith(b"\x89PNG"):
        raise _invalid("bad_drawing")
    # Count ink with Pillow (D5)
    try:
        from PIL import Image
        import io

        img = Image.open(io.BytesIO(raw)).convert("RGBA")
        total = img.width * img.height
        if total == 0:
            raise _invalid("no_ink")
        non_transparent = sum(1 for px in img.getdata() if px[3] > 0)
        ratio = non_transparent / total
        if ratio < settings_min_ratio:
            raise _invalid("no_ink")
    except HTTPException:
        raise
    except Exception:
        raise _invalid("bad_drawing")


async def process_answer(session_id: str, body: AnswerRequest) -> dict:
    from app.config import load_settings

    try:
        settings = load_settings()
        max_bytes = settings.max_drawing_bytes
        min_ratio = settings.min_ink_ratio
    except Exception:
        max_bytes = 300_000
        min_ratio = 0.01

    row = await get_session(session_id)
    topic_id: str = row["topic"]
    step: int = row["step"]
    path: str | None = row["path"]
    clue_level: int = row["clue_level"]

    # --- What next? card answer ---
    if step == 7:
        card_id = f"{topic_id}:next"
        if body.card_id != card_id:
            raise _stale()
        # Pick a next topic (D8)
        topic_data = get_topic(topic_id)
        next_topic: str | None = None
        if body.chip_ids and topic_data:
            chosen_id = body.chip_ids[0]
            for nc in topic_data.get("next_cards", []):
                if nc["id"] == chosen_id:
                    next_topic = nc.get("topic_id")
                    break
        return AnswerResult(
            accepted=True,
            state="next_cards",
            step=None,
            feedback=None,
            creation=None,
            next_topic=next_topic,
        ).model_dump()

    # --- Completed guard ---
    if row.get("completed_at") is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"error": {"code": "session_completed", "message": "Session already completed."}},
        )

    expected_card_id = f"{topic_id}:{step}"
    if body.card_id != expected_card_id:
        raise _stale()

    topic_data = get_topic(topic_id)
    if topic_data is None:
        raise HTTPException(status_code=500, detail="Content missing")

    steps = topic_data["steps"]
    step_data = steps[step - 1]
    inp = step_data.get("input", {})
    kind = inp.get("kind")
    chips_in_step = inp.get("chips", [])
    chip_ids_valid = {c["id"] for c in chips_in_step}

    new_path = path  # may be overwritten
    feedback_text: str | None = None
    is_own_idea = False

    # --- Reveal (D7) ---
    if body.reveal:
        if clue_level < 3:
            raise _invalid("reveal_locked")
        default_path = step_data.get("default_path") or path or (list(chip_ids_valid)[0] if chip_ids_valid else None)
        await _atomic_advance(session_id, step, default_path, reset_clue=True)
        return _build_result(topic_id, step, topic_data, default_path, None, None)

    # --- Validate by kind ---
    if kind == "ack":
        # Only "continue" type answers are valid — chip_ids should be absent
        if body.chip_ids:
            raise _invalid("unexpected_payload")

    elif kind == "chips":
        chip_ids = body.chip_ids or []
        if len(chip_ids) != 1:
            raise _invalid("chip_count")
        chosen = chip_ids[0]
        if chosen not in chip_ids_valid:
            # check if it is own_idea chip
            own_chips = [c for c in chips_in_step if c.get("own_idea")]
            own_ids = {c["id"] for c in own_chips}
            if chosen not in own_ids:
                raise _invalid("bad_chip")
            is_own_idea = True
            # own_idea on a chips step requires a drawing
            _validate_drawing(body.drawing_png_base64, max_bytes, min_ratio)
        else:
            # regular chip — check if own_idea flag
            chosen_chip = next((c for c in chips_in_step if c["id"] == chosen), None)
            if chosen_chip and chosen_chip.get("own_idea"):
                is_own_idea = True
                _validate_drawing(body.drawing_png_base64, max_bytes, min_ratio)
        # path routing (sets_path)
        if step_data.get("sets_path"):
            path_map = step_data.get("path_map") or {}
            new_path = path_map.get(chosen, chosen)
        # feedback
        fb_raw = step_data.get("feedback") or {}
        if isinstance(fb_raw, dict):
            feedback_text = fb_raw.get(chosen)

    elif kind == "multi_chips":
        chip_ids = body.chip_ids or []
        min_c = inp.get("min", 1)
        max_c = inp.get("max", len(chips_in_step))
        if not (min_c <= len(chip_ids) <= max_c):
            raise _invalid("chip_count")
        for cid in chip_ids:
            if cid not in chip_ids_valid:
                raise _invalid("bad_chip")
        # sets_path: use first chip
        if step_data.get("sets_path"):
            path_map = step_data.get("path_map") or {}
            new_path = path_map.get(chip_ids[0], chip_ids[0])
        fb_raw = step_data.get("feedback") or {}
        if isinstance(fb_raw, dict) and chip_ids:
            feedback_text = fb_raw.get(chip_ids[0])

    elif kind == "draw":
        # drawing required
        _validate_drawing(body.drawing_png_base64, max_bytes, min_ratio)
        is_own_idea = True
        # optional starter chip
        if body.chip_ids:
            starter = body.chip_ids[0]
            if starter not in chip_ids_valid:
                raise _invalid("bad_chip")
            fb_raw = step_data.get("feedback") or {}
            if isinstance(fb_raw, dict):
                feedback_text = fb_raw.get(starter)
    else:
        raise _invalid("unexpected_payload")

    # --- Atomic advance ---
    result_row = await _atomic_advance(session_id, step, new_path, reset_clue=False)
    if result_row is None:
        raise _stale()

    new_step = result_row["step"]
    is_complete = new_step == 7

    # --- Emit events ---
    if is_own_idea:
        await emit(session_id, "own_idea_submitted", step, {"topic": topic_id})
    elif step_data.get("guess_step") and kind == "chips" and body.chip_ids:
        # only non-own chips on a guess step fire guess_chip_tapped
        chosen_id = (body.chip_ids or [""])[0]
        chosen_chip_obj = next((c for c in chips_in_step if c["id"] == chosen_id), None)
        if chosen_chip_obj and not chosen_chip_obj.get("own_idea"):
            await emit(session_id, "guess_chip_tapped", step, {"chip_id": chosen_id})

    if is_complete:
        clues_total_row = await db.fetch_one(
            "SELECT COUNT(*) AS total FROM events WHERE session_id = %s AND type = 'clue_used'",
            (session_id,),
        )
        clues_total = int((clues_total_row or {}).get("total", 0))
        await emit(
            session_id,
            "session_completed",
            6,
            {"topic": topic_id, "clues_total": clues_total},
        )

    # --- Build creation block (step 6 only) ---
    creation_out = None
    if step == 6:
        creation_data = step_data.get("creation")
        if creation_data:
            creation_text = resolve(creation_data.get("text"), new_path) or ""
            creation_out = CreationOut(text=creation_text, image=None)

    return _build_result(topic_id, new_step, topic_data, new_path, feedback_text, creation_out)


def _build_result(
    topic_id: str,
    new_step: int,
    topic_data: dict,
    path: str | None,
    feedback: str | None,
    creation: CreationOut | None,
) -> dict:
    state = "next_cards" if new_step == 7 else "step"
    return AnswerResult(
        accepted=True,
        state=state,  # type: ignore[arg-type]
        step=None if new_step == 7 else new_step,
        feedback=feedback,
        creation=creation,
        next_topic=None,
    ).model_dump()


async def _atomic_advance(
    session_id: str, current_step: int, new_path: str | None, reset_clue: bool
) -> dict | None:
    """
    Atomically increment step. Zero rows returned → 409 stale_card.
    When step 6 is accepted, also sets completed_at.
    """
    next_step = current_step + 1  # 6+1 = 7 = next_cards

    if current_step == 6:
        # Completing: set completed_at
        row = await db.fetch_one(
            """
            UPDATE sessions
               SET step = %s,
                   path = COALESCE(%s, path),
                   clue_level = 0,
                   completed_at = now()
             WHERE id = %s AND step = %s
            RETURNING step, path, clue_level, completed_at
            """,
            (next_step, new_path, session_id, current_step),
        )
    elif reset_clue:
        row = await db.fetch_one(
            """
            UPDATE sessions
               SET step = step + 1,
                   path = COALESCE(%s, path),
                   clue_level = 0
             WHERE id = %s AND step = %s
            RETURNING step, path, clue_level, completed_at
            """,
            (new_path, session_id, current_step),
        )
    else:
        row = await db.fetch_one(
            """
            UPDATE sessions
               SET step = step + 1,
                   path = COALESCE(%s, path),
                   clue_level = 0
             WHERE id = %s AND step = %s
            RETURNING step, path, clue_level, completed_at
            """,
            (new_path, session_id, current_step),
        )
    return row
