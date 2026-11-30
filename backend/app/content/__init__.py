"""Content loader: reads and validates topic JSON files from CONTENT_DIR (Appendix C)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class ContentError(RuntimeError):
    """Raised when a content file is missing or malformed."""


def _content_dir(settings_content_dir: str) -> Path:
    """Resolve the content directory, checking both the raw path and repo-root-relative."""
    p = Path(settings_content_dir)
    if p.is_dir():
        return p
    # When running from backend/, "../content" resolves relative to CWD.
    # Also try repo root relative to this file's location: backend/app/content/__init__.py
    # repo root is 4 levels up.
    candidate = Path(__file__).resolve().parents[3] / "content"
    if candidate.is_dir():
        return candidate
    raise ContentError(
        f"Content directory not found: {settings_content_dir!r} (also tried {candidate})"
    )


def load_topic(topic_id: str, content_dir: str) -> dict[str, Any]:
    """Load and return the parsed JSON for *topic_id*."""
    base = _content_dir(content_dir)
    path = base / f"{topic_id}.json"
    if not path.is_file():
        raise ContentError(f"Topic file not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ContentError(f"Invalid JSON in {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ContentError(f"Expected a JSON object in {path}")
    return data


def list_topics(content_dir: str) -> list[str]:
    """Return a sorted list of topic IDs available in *content_dir*."""
    try:
        base = _content_dir(content_dir)
    except ContentError:
        return []
    return sorted(p.stem for p in base.glob("*.json") if p.stem != "schema")


def get_step(topic: dict[str, Any], step_n: int) -> dict[str, Any] | None:
    """Return the step dict with ``n == step_n``, or None if not found."""
    for s in topic.get("steps") or []:
        if s.get("n") == step_n:
            return s
    return None


def total_steps(topic: dict[str, Any]) -> int:
    """Return the number of steps in *topic*."""
    return len(topic.get("steps") or [])


def get_clue_text(step: dict[str, Any], level: int) -> str | None:
    """Return the clue text for *level* (1-based), or None if no clue at that level."""
    clues: list[str] = step.get("clues") or []
    idx = level - 1
    if 0 <= idx < len(clues):
        return clues[idx]
    return None


def has_clues(step: dict[str, Any]) -> bool:
    """Return True if the step has at least one clue."""
    return bool(step.get("clues"))
