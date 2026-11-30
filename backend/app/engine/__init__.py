"""Engine: card assembly helper shared by the sessions router.

Assembles a Card response from a session DB row + topic content JSON.
Phase 5: calls get_image for the card's image query and each next_card entry.
"""

from __future__ import annotations

import asyncio
import logging
import sys
from pathlib import Path
from typing import Any

logger = logging.getLogger("cardengine.engine")

# ---------------------------------------------------------------------------
# sys.path shim so `from images import get_image` works when running from
# backend/ directory (or repo root).  backend/images/__init__.py is Dev B's.
# ---------------------------------------------------------------------------
_BACKEND_DIR = Path(__file__).resolve().parents[2]  # backend/
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

try:
    from images import get_image as _get_image  # type: ignore[import]
except ImportError:
    _get_image = None  # type: ignore[assignment]


async def get_image_safe(
    query: str | None,
    source: str | None,
    timeout_s: float,
) -> dict[str, Any] | None:
    """Call get_image and return the result dict, or None if no query / get_image unavailable."""
    if not query:
        return None
    if _get_image is None:
        logger.warning("images.get_image not available; returning None")
        return None
    try:
        result = await _get_image(query, source=source, timeout_s=timeout_s)
        return result
    except Exception:
        logger.warning("get_image raised for query %r", query, exc_info=True)
        return None


def _image_out(result: dict[str, Any] | None) -> dict[str, Any] | None:
    """Convert a get_image result dict to the ImageOut shape, or None on fallback/missing."""
    if result is None:
        return None
    if result.get("is_fallback"):
        return None
    return {
        "url": result["url"],
        "credit": result["credit"],
        "alt": result.get("alt", ""),
    }


def _chip_list(input_data: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not input_data:
        return []
    raw = input_data.get("chips") or []
    return [
        {"id": c["id"], "label": c["label"], "own_idea": c.get("own_idea", False)}
        for c in raw
    ]


def build_card_input(step: dict[str, Any]) -> dict[str, Any] | None:
    inp = step.get("input")
    if not inp:
        return None
    return {
        "kind": inp["kind"],
        "min": inp.get("min"),
        "max": inp.get("max"),
        "chips": _chip_list(inp),
    }


async def assemble_card(
    *,
    session: dict[str, Any],
    topic: dict[str, Any],
    step: dict[str, Any] | None,
    image_timeout_s: float,
    card_budget_s: float,
) -> dict[str, Any]:
    """Assemble the full Card payload.

    Wraps expensive work in asyncio.wait_for(card_budget_s).
    On timeout returns a text-only fallback card with is_fallback=True.
    """
    topic_id: str = session["topic_id"]
    session_id: str = str(session["id"])
    clue_level: int = session.get("clue_level") or 0
    total: int = len(topic.get("steps") or [])

    is_next_cards = step is None

    async def _build() -> dict[str, Any]:
        image_dict: dict[str, Any] | None = None
        is_fallback = False

        if not is_next_cards:
            q = step.get("image_query")  # type: ignore[union-attr]
            src = step.get("image_source")  # type: ignore[union-attr]
            if q:
                result = await get_image_safe(q, src, image_timeout_s)
                if result and not result.get("is_fallback"):
                    image_dict = _image_out(result)
                else:
                    is_fallback = True

            card_id = f"{topic_id}:{step['n']}"  # type: ignore[index]
            text = step.get("text", "")  # type: ignore[union-attr]
            card_input = build_card_input(step)  # type: ignore[arg-type]
            clues_info = {
                "available": 3,
                "used": clue_level,
                "reveal_available": clue_level == 3,
            }
            return {
                "session_id": session_id,
                "topic": topic_id,
                "state": "step",
                "step": step["n"],  # type: ignore[index]
                "total_steps": total,
                "card_id": card_id,
                "text": text,
                "image": image_dict,
                "input": card_input,
                "clues": clues_info,
                "ai_comment": None,
                "is_fallback": is_fallback,
                "next_cards": None,
            }
        else:
            # next_cards state
            next_cards_data: list[dict[str, Any]] = topic.get("next_cards") or []
            next_cards_out: list[dict[str, Any]] = []
            for nc in next_cards_data:
                nc_q = nc.get("image_query")
                nc_src = nc.get("image_source")
                nc_result = await get_image_safe(nc_q, nc_src, image_timeout_s) if nc_q else None
                nc_image = _image_out(nc_result) if nc_result else None
                next_cards_out.append({
                    "id": nc["id"],
                    "label": nc["label"],
                    "image": nc_image,
                    "topic_id": nc.get("topic_id"),
                })
            return {
                "session_id": session_id,
                "topic": topic_id,
                "state": "next_cards",
                "step": None,
                "total_steps": total,
                "card_id": f"{topic_id}:next",
                "text": topic.get("next_text", "What do you want to find out next?"),
                "image": None,
                "input": None,
                "clues": {"available": 0, "used": 0, "reveal_available": False},
                "ai_comment": None,
                "is_fallback": False,
                "next_cards": next_cards_out,
            }

    try:
        return await asyncio.wait_for(_build(), timeout=card_budget_s)
    except asyncio.TimeoutError:
        logger.warning("Card assembly timed out for session %s", session_id)
        # text-only fallback card
        if not is_next_cards:
            return {
                "session_id": session_id,
                "topic": topic_id,
                "state": "step",
                "step": step["n"] if step else None,  # type: ignore[index]
                "total_steps": total,
                "card_id": f"{topic_id}:{step['n'] if step else 'unknown'}",  # type: ignore[index]
                "text": step.get("text", "") if step else "",  # type: ignore[union-attr]
                "image": None,
                "input": build_card_input(step) if step else None,
                "clues": {
                    "available": 3,
                    "used": clue_level,
                    "reveal_available": clue_level == 3,
                },
                "ai_comment": None,
                "is_fallback": True,
                "next_cards": None,
            }
        else:
            return {
                "session_id": session_id,
                "topic": topic_id,
                "state": "next_cards",
                "step": None,
                "total_steps": total,
                "card_id": f"{topic_id}:next",
                "text": topic.get("next_text", "What do you want to find out next?"),
                "image": None,
                "input": None,
                "clues": {"available": 0, "used": 0, "reveal_available": False},
                "ai_comment": None,
                "is_fallback": True,
                "next_cards": [
                    {
                        "id": nc["id"],
                        "label": nc["label"],
                        "image": None,
                        "topic_id": nc.get("topic_id"),
                    }
                    for nc in (topic.get("next_cards") or [])
                ],
            }


def _prefetch_step_image(
    step: dict[str, Any] | None,
    topic: dict[str, Any],
    image_timeout_s: float,
) -> None:
    """Fire-and-forget image prefetch for the given step (or next_cards entries)."""
    if step is None:
        # Warm next_cards images
        for nc in topic.get("next_cards") or []:
            q = nc.get("image_query")
            src = nc.get("image_source")
            if q:
                asyncio.create_task(_silent_prefetch(q, src, image_timeout_s))
    else:
        q = step.get("image_query")
        src = step.get("image_source")
        if q:
            asyncio.create_task(_silent_prefetch(q, src, image_timeout_s))


async def _silent_prefetch(query: str, source: str | None, timeout_s: float) -> None:
    try:
        await get_image_safe(query, source, timeout_s)
    except Exception:
        pass
