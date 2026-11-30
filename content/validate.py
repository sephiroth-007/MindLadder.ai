#!/usr/bin/env python3
"""Validate all topic JSON files in CONTENT_DIR (default: content/)."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

CHIP_ID_RE = re.compile(r"^[a-z0-9_]+$")
VALID_SOURCES = {"wikimedia", "nasa", "pexels", None}
VALID_INPUT_KINDS = {"draw", "chips", "multi_chips", "ack"}
MAX_WORDS = 12


def check_words(value: str, location: str, errors: list[str]) -> None:
    words = value.split()
    if len(words) > MAX_WORDS:
        errors.append(
            f"{location}: exceeds {MAX_WORDS} words ({len(words)} words): {value!r}"
        )


def check_text_or_map(
    value: object,
    location: str,
    paths: set[str] | None,
    errors: list[str],
    *,
    allow_null: bool = False,
    check_word_limit: bool = True,
) -> None:
    if value is None:
        if not allow_null:
            errors.append(f"{location}: must not be null")
        return
    if isinstance(value, str):
        if not value.strip():
            errors.append(f"{location}: must not be empty")
        elif check_word_limit:
            check_words(value, location, errors)
        return
    if isinstance(value, dict):
        if not value:
            errors.append(f"{location}: path map must not be empty")
            return
        if paths is not None:
            missing = sorted(paths - set(value.keys()))
            if missing:
                errors.append(f"{location}: missing path keys {missing}")
        for k, v in value.items():
            if not isinstance(v, str) or not v.strip():
                errors.append(f"{location}[{k!r}]: must be a non-empty string")
            elif check_word_limit:
                check_words(v, f"{location}[{k!r}]", errors)
        return
    errors.append(f"{location}: expected string or object, got {type(value).__name__}")


def validate_topic(
    path: Path,
    topic: dict,
    all_topic_ids: set[str],
    schema: dict,
    check_paths: bool,
) -> list[str]:
    errors: list[str] = []
    prefix = path.name

    # Optional jsonschema check if installed
    try:
        import jsonschema  # type: ignore

        try:
            jsonschema.validate(instance=topic, schema=schema)
        except jsonschema.ValidationError as exc:
            errors.append(f"{prefix}: schema error: {exc.message}")
    except ImportError:
        pass

    # V1: filename equals id, 6 steps numbered 1..6, 2..3 next_cards
    topic_id = topic.get("id")
    if topic_id != path.stem:
        errors.append(f"{prefix}: id {topic_id!r} must equal filename stem {path.stem!r}")

    if isinstance(topic.get("next_text"), str):
        check_words(topic["next_text"], f"{prefix}.next_text", errors)
    else:
        errors.append(f"{prefix}.next_text: must be a string")

    steps = topic.get("steps")
    if not isinstance(steps, list) or len(steps) != 6:
        errors.append(f"{prefix}: must have exactly 6 steps")
        return errors

    for idx, step in enumerate(steps, start=1):
        if step.get("n") != idx:
            errors.append(f"{prefix} step {idx}: n={step.get('n')!r} must be {idx}")

    # V6: exactly one sets_path: true (moon: step 2, sky: step 1)
    path_steps = [s for s in steps if s.get("sets_path") is True]
    if len(path_steps) != 1:
        errors.append(f"{prefix}: expected exactly 1 step with sets_path=true, got {len(path_steps)}")
        declared_paths: set[str] | None = None
        path_step_n = 7
    else:
        ps = path_steps[0]
        path_step_n = ps["n"]
        if topic_id == "moon-animal" and path_step_n != 2:
            errors.append(f"{prefix}: moon-animal sets_path must be on step 2")
        if topic_id == "sky-blue" and path_step_n != 1:
            errors.append(f"{prefix}: sky-blue sets_path must be on step 1")
        pmap = ps.get("path_map")
        if isinstance(pmap, dict) and pmap:
            declared_paths = set(pmap.values())
        else:
            chip_ids = [c.get("id") for c in ps.get("input", {}).get("chips", []) if isinstance(c, dict)]
            declared_paths = set(chip_ids)
        if not ps.get("default_path") or ps["default_path"] not in declared_paths:
            errors.append(f"{prefix} step {path_step_n}: default_path must be in {sorted(declared_paths)}")

    for idx, step in enumerate(steps):
        n = step.get("n", idx + 1)
        sloc = f"{prefix} step {n}"
        active_paths = declared_paths if (declared_paths and n > path_step_n) else None

        # V2 + V6 on text and image_query
        check_text_or_map(step.get("text"), f"{sloc}.text", active_paths, errors)
        check_text_or_map(
            step.get("image_query"),
            f"{sloc}.image_query",
            active_paths,
            errors,
            allow_null=True,
            check_word_limit=False,
        )

        # V8: image_source
        if step.get("image_source") not in VALID_SOURCES:
            errors.append(f"{sloc}.image_source: invalid value {step.get('image_source')!r}")

        # V3: exactly 3 clues, each <= 12 words
        clues = step.get("clues")
        if not isinstance(clues, list) or len(clues) != 3:
            errors.append(f"{sloc}.clues: must have exactly 3 clues")
        else:
            for ci, clue in enumerate(clues, start=1):
                if not isinstance(clue, str) or not clue.strip():
                    errors.append(f"{sloc}.clues[{ci}]: must be a non-empty string")
                else:
                    check_words(clue, f"{sloc}.clues[{ci}]", errors)

        # V4, V5, V9: input & chips
        inp = step.get("input") or {}
        kind = inp.get("kind")
        if kind not in VALID_INPUT_KINDS:
            errors.append(f"{sloc}.input.kind: invalid {kind!r}")
        chips = inp.get("chips") or []
        seen_ids: set[str] = set()
        for c in chips:
            cid = c.get("id", "")
            if not CHIP_ID_RE.match(cid):
                errors.append(f"{sloc}: chip id {cid!r} must match [a-z0-9_]+")
            if cid in seen_ids:
                errors.append(f"{sloc}: duplicate chip id {cid!r}")
            seen_ids.add(cid)
            check_words(c.get("label", ""), f"{sloc}.chip[{cid!r}]", errors)

        if kind == "draw":
            if len(chips) > 3:
                errors.append(f"{sloc}: draw allows 0 to 3 starter chips, got {len(chips)}")
        elif kind == "chips":
            if not (2 <= len(chips) <= 5):
                errors.append(f"{sloc}: chips requires 2 to 5 chips, got {len(chips)}")
            if inp.get("min") != 1 or inp.get("max") != 1:
                errors.append(f"{sloc}: chips requires min=1 and max=1")
        elif kind == "multi_chips":
            cmin, cmax = inp.get("min", 0), inp.get("max", 0)
            if not (1 <= cmin <= cmax <= len(chips)):
                errors.append(f"{sloc}: multi_chips requires 1 <= min <= max <= {len(chips)}")
        elif kind == "ack":
            if chips:
                errors.append(f"{sloc}: ack must have no chips")

        # V5: guess_step
        if step.get("guess_step") is True:
            own_chips = [c for c in chips if c.get("id") == "own" and c.get("own_idea") is True]
            non_own = [c for c in chips if c.get("id") != "own"]
            if len(own_chips) != 1 or len(non_own) != 3:
                errors.append(f"{sloc}: guess_step=true requires 3 guess chips plus one id='own' with own_idea=true")

        # V7: ai_on_answer -> next step show_ai_comment + canned_ai
        if step.get("ai_on_answer") is True:
            if idx + 1 >= len(steps):
                errors.append(f"{sloc}: ai_on_answer=true cannot be on last step")
            else:
                nxt = steps[idx + 1]
                if nxt.get("show_ai_comment") is not True or not isinstance(nxt.get("canned_ai"), dict):
                    errors.append(f"{sloc}: next step {nxt.get('n')} must have show_ai_comment=true and canned_ai")

        if isinstance(step.get("canned_ai"), dict):
            for k in ("praise", "question"):
                v = step["canned_ai"].get(k, "")
                if not isinstance(v, str) or not v.strip():
                    errors.append(f"{sloc}.canned_ai.{k}: must be non-empty string")
                else:
                    check_words(v, f"{sloc}.canned_ai.{k}", errors)

        # V2: feedback lines <= 12 words
        fb = step.get("feedback")
        if isinstance(fb, dict):
            for k, v in fb.items():
                check_words(v, f"{sloc}.feedback[{k!r}]", errors)

        # creation allowed on step 6 only
        creation = step.get("creation")
        if creation is not None:
            if n != 6:
                errors.append(f"{sloc}: creation is allowed on step 6 only")
            elif isinstance(creation, dict):
                check_text_or_map(creation.get("text"), f"{sloc}.creation.text", active_paths, errors)
                check_text_or_map(
                    creation.get("image_query"),
                    f"{sloc}.creation.image_query",
                    active_paths,
                    errors,
                    allow_null=True,
                    check_word_limit=False,
                )

    # V1 + V10: next_cards
    next_cards = topic.get("next_cards")
    if not isinstance(next_cards, list) or not (2 <= len(next_cards) <= 3):
        errors.append(f"{prefix}: next_cards must have 2 to 3 entries")
    else:
        for nc in next_cards:
            check_words(nc.get("label", ""), f"{prefix}.next_cards[{nc.get('id')!r}].label", errors)
            if nc.get("image_source") not in VALID_SOURCES:
                errors.append(f"{prefix}.next_cards[{nc.get('id')!r}]: invalid image_source")
            tid = nc.get("topic_id")
            if tid is not None and tid not in all_topic_ids:
                errors.append(f"{prefix}.next_cards[{nc.get('id')!r}]: unknown topic_id {tid!r}")

    # Optional --paths walk: verify every declared path resolves step 1..6
    if check_paths and declared_paths:
        for p in sorted(declared_paths):
            for s in steps:
                for field in ("text", "image_query"):
                    val = s.get(field)
                    if isinstance(val, dict) and p not in val:
                        errors.append(f"{prefix} path={p!r} step {s['n']}: missing {field}")

    return errors


def main() -> int:
    check_paths = "--paths" in sys.argv[1:]
    default_dir = Path(__file__).resolve().parent
    content_dir = Path(os.environ.get("CONTENT_DIR", str(default_dir)))
    schema_path = default_dir / "schema.json"

    if not content_dir.is_dir():
        print(f"ERROR: CONTENT_DIR does not exist: {content_dir}", file=sys.stderr)
        return 1

    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    topic_files = sorted(p for p in content_dir.glob("*.json") if p.name != "schema.json")
    if not topic_files:
        print(f"ERROR: No topic JSON files found in {content_dir}", file=sys.stderr)
        return 1

    topics = {p: json.loads(p.read_text(encoding="utf-8")) for p in topic_files}
    all_topic_ids = {t.get("id") for t in topics.values() if isinstance(t.get("id"), str)}

    all_errors: list[str] = []
    for p, t in topics.items():
        all_errors.extend(validate_topic(p, t, all_topic_ids, schema, check_paths))

    if all_errors:
        for err in all_errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    print(f"Validated {len(topics)} topic(s) in {content_dir}: OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

