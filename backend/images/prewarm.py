#!/usr/bin/env python3
"""Prewarm IMAGE_CACHE_FILE with every image query from content/*.json."""

from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from images import get_image  # noqa: E402


def _collect_queries(content_dir: Path) -> list[tuple[str, str | None]]:
    """Return unique (query, source_hint) pairs across all topics and paths."""
    seen: dict[str, str | None] = {}

    def add(q: str | None, src: str | None) -> None:
        if not q or not isinstance(q, str):
            return
        key = q.strip().lower()
        if key and key not in seen:
            seen[key] = src

    for path in sorted(content_dir.glob("*.json")):
        if path.name == "schema.json":
            continue
        topic = json.loads(path.read_text(encoding="utf-8"))
        for step in topic.get("steps", []):
            src = step.get("image_source")
            iq = step.get("image_query")
            if isinstance(iq, str):
                add(iq, src)
            elif isinstance(iq, dict):
                for val in iq.values():
                    add(val, src)
            creation = step.get("creation")
            if isinstance(creation, dict):
                ciq = creation.get("image_query")
                if isinstance(ciq, str):
                    add(ciq, src)
                elif isinstance(ciq, dict):
                    for val in ciq.values():
                        add(val, src)
        for nc in topic.get("next_cards", []):
            add(nc.get("image_query"), nc.get("image_source"))

    return [(k, v) for k, v in seen.items()]


async def _run() -> int:
    default_content = REPO_ROOT / "content"
    content_dir = Path(os.environ.get("CONTENT_DIR", str(default_content)))
    if not content_dir.is_dir():
        print(f"ERROR: CONTENT_DIR not found: {content_dir}", file=sys.stderr)
        return 1

    queries = _collect_queries(content_dir)
    if not queries:
        print("ERROR: No image queries found.", file=sys.stderr)
        return 1

    fallbacks = 0
    print(f"{'QUERY':<30} {'SOURCE':<12} {'CREDIT'}")
    print("-" * 80)
    for query, source in queries:
        res = await get_image(query, source=source)
        print(f"{query:<30} {res['source']:<12} {res['credit']}")
        if res.get("is_fallback"):
            fallbacks += 1

    print("-" * 80)
    print(f"Total queries: {len(queries)}, Fallbacks: {fallbacks}")
    return 1 if fallbacks > 0 else 0


def main() -> int:
    return asyncio.run(_run())


if __name__ == "__main__":
    raise SystemExit(main())

