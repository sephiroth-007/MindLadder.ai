"""Content loader: reads every *.json in CONTENT_DIR, validates rules from Appendix C."""

from __future__ import annotations

import json
import os
import re
import random
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Word-limit helper (V2 / D10)
# ---------------------------------------------------------------------------

def check_words(text: str) -> bool:
    """Return True if text has 12 words or fewer (split on whitespace)."""
    return len(text.split()) <= 12


def assert_words(text: str, context: str) -> None:
    if not check_words(text):
        raise ValueError(f"Text exceeds 12 words in {context!r}: {text!r}")


# ---------------------------------------------------------------------------
# Path-resolution helper
# ---------------------------------------------------------------------------

def resolve(field: str | dict[str, Any] | None, path: str | None) -> str | None:
    """Return the string value from a field that may be path-keyed."""
    if field is None:
        return None
    if isinstance(field, str):
        return field
    if isinstance(field, dict):
        if path and path in field:
            return field[path]
        # fall back to any value
        for v in field.values():
            if v is not None:
                return v
        return None
    return str(field)


# ---------------------------------------------------------------------------
# In-memory topic store
# ---------------------------------------------------------------------------

_topics: dict[str, dict[str, Any]] = {}


def get_topics() -> dict[str, dict[str, Any]]:
    return _topics


def get_topic(topic_id: str) -> dict[str, Any] | None:
    return _topics.get(topic_id)


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

VALID_KINDS = {"draw", "chips", "multi_chips", "ack"}
VALID_SOURCES = {"wikimedia", "nasa", "pexels", None}
CHIP_ID_RE = re.compile(r"^[a-z0-9_]+$")


def _validate_step(step: dict, topic_id: str, paths: list[str]) -> None:
    n = step["n"]
    ctx = f"{topic_id} step {n}"

    # text
    text = step.get("text")
    if isinstance(text, str):
        assert_words(text, f"{ctx} text")
    elif isinstance(text, dict):
        for path_key, t in text.items():
            assert_words(t, f"{ctx} text[{path_key}]")

    # clues (V3)
    clues = step.get("clues", [])
    if len(clues) != 3:
        raise ValueError(f"{ctx}: must have exactly 3 clues, got {len(clues)}")
    for c in clues:
        assert_words(c, f"{ctx} clue")

    # input validation
    inp = step.get("input", {})
    kind = inp.get("kind")
    if kind not in VALID_KINDS:
        raise ValueError(f"{ctx}: unknown input kind {kind!r}")

    chips = inp.get("chips", [])

    # chip id uniqueness (V9)
    ids = [c["id"] for c in chips]
    if len(ids) != len(set(ids)):
        raise ValueError(f"{ctx}: duplicate chip ids")
    for cid in ids:
        if not CHIP_ID_RE.match(cid):
            raise ValueError(f"{ctx}: invalid chip id {cid!r}")

    # chip label word count
    for c in chips:
        assert_words(c["label"], f"{ctx} chip label")

    # guess_step (V5): exactly 3 non-own + 1 own chip
    if step.get("guess_step"):
        own_chips = [c for c in chips if c.get("own_idea")]
        non_own = [c for c in chips if not c.get("own_idea")]
        if len(own_chips) != 1 or len(non_own) != 3:
            raise ValueError(f"{ctx}: guess_step needs 3 guess chips + 1 own chip")

    # image_source (V8)
    src = step.get("image_source")
    if src not in VALID_SOURCES:
        raise ValueError(f"{ctx}: invalid image_source {src!r}")

    # feedback word count
    feedback = step.get("feedback") or {}
    if isinstance(feedback, dict):
        for k, v in feedback.items():
            if v:
                assert_words(v, f"{ctx} feedback[{k}]")

    # canned_ai word count
    canned = step.get("canned_ai")
    if canned:
        assert_words(canned["praise"], f"{ctx} canned_ai.praise")
        assert_words(canned["question"], f"{ctx} canned_ai.question")

    # creation (step 6 only)
    creation = step.get("creation")
    if creation:
        ct = creation.get("text")
        if isinstance(ct, str):
            assert_words(ct, f"{ctx} creation.text")
        elif isinstance(ct, dict):
            for k, v in ct.items():
                assert_words(v, f"{ctx} creation.text[{k}]")

    # V7: ai_on_answer step must be followed by show_ai_comment step (checked at topic level)


def _validate_topic(data: dict, filename: str) -> None:
    topic_id = data.get("id", "")
    if Path(filename).stem != topic_id:
        raise ValueError(f"File name {filename!r} does not match id {topic_id!r}")

    steps = data.get("steps", [])
    # V1: exactly 6 steps numbered 1-6
    if len(steps) != 6:
        raise ValueError(f"{topic_id}: must have exactly 6 steps, got {len(steps)}")
    for i, step in enumerate(steps, 1):
        if step["n"] != i:
            raise ValueError(f"{topic_id}: step {i} has n={step['n']}")

    # find which step sets path
    sets_path_steps = [s for s in steps if s.get("sets_path")]
    if len(sets_path_steps) != 1:
        raise ValueError(f"{topic_id}: exactly one step must have sets_path=true (V6)")

    path_step = sets_path_steps[0]
    path_map = path_step.get("path_map") or {}
    all_paths = list(path_map.values()) if path_map else []

    for step in steps:
        _validate_step(step, topic_id, all_paths)

    # V7: ai_on_answer step immediately followed by show_ai_comment
    for i in range(len(steps) - 1):
        if steps[i].get("ai_on_answer"):
            if not steps[i + 1].get("show_ai_comment"):
                raise ValueError(
                    f"{topic_id}: step {steps[i]['n']} ai_on_answer=true "
                    f"but step {steps[i+1]['n']} show_ai_comment=false (V7)"
                )
            if not steps[i + 1].get("canned_ai"):
                raise ValueError(
                    f"{topic_id}: step {steps[i+1]['n']} show_ai_comment=true "
                    f"but missing canned_ai (V7)"
                )

    # next_cards (V1, V10)
    next_cards = data.get("next_cards", [])
    if not (2 <= len(next_cards) <= 3):
        raise ValueError(f"{topic_id}: next_cards must have 2-3 entries")
    for nc in next_cards:
        assert_words(nc["label"], f"{topic_id} next_card label")

    assert_words(data.get("next_text", ""), f"{topic_id} next_text")


def load_content(content_dir: str) -> dict[str, dict[str, Any]]:
    """Load and validate every *.json in content_dir. Raises ValueError on any violation."""
    result: dict[str, dict[str, Any]] = {}
    p = Path(content_dir)
    files = sorted(p.glob("*.json"))
    if not files:
        raise ValueError(f"No .json files found in {content_dir!r}")
    for f in files:
        if f.name == "schema.json":
            continue
        with f.open(encoding="utf-8") as fh:
            data = json.load(fh)
        _validate_topic(data, f.stem)
        result[data["id"]] = data
    return result


def init_content(content_dir: str) -> None:
    """Load content into the in-memory store. Called at startup."""
    global _topics
    _topics = load_content(content_dir)


# ---------------------------------------------------------------------------
# Card-building helpers
# ---------------------------------------------------------------------------

def shuffle_chips(
    chips: list[dict], session_id: str, step: int
) -> list[dict]:
    """Shuffle guess chips deterministically; own_idea chip always last."""
    own = [c for c in chips if c.get("own_idea")]
    others = [c for c in chips if not c.get("own_idea")]
    rng = random.Random(f"{session_id}:{step}")
    rng.shuffle(others)
    return others + own


def build_card_input(step_data: dict, session_id: str, step_n: int) -> dict:
    """Build the `input` block for a card response."""
    inp = step_data.get("input", {})
    kind = inp.get("kind")
    chips_raw = inp.get("chips", [])

    # Determine if we need to shuffle (guess_step or draw starter chips)
    is_guess = step_data.get("guess_step", False)
    is_draw = kind == "draw"

    if is_guess:
        chips_out = shuffle_chips(chips_raw, session_id, step_n)
    else:
        chips_out = chips_raw

    result: dict = {"kind": kind}
    if inp.get("min") is not None:
        result["min"] = inp["min"]
    if inp.get("max") is not None:
        result["max"] = inp["max"]
    if chips_out:
        result["chips"] = [
            {"id": c["id"], "label": c["label"], "own_idea": c.get("own_idea", False)}
            for c in chips_out
        ]
    return result
