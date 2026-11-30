"""Phase 2 unit tests: content loader, word-check, card assembly (all mocked, no DB)."""

from __future__ import annotations

import pytest
from app.content.loader import (
    assert_words,
    build_card_input,
    check_words,
    resolve,
    shuffle_chips,
    _validate_topic,
)
from tests.fixtures.fixture_topic import FIXTURE_TOPIC


def test_check_words_12_ok():
    assert check_words("one two three four five six seven eight nine ten eleven twelve")


def test_check_words_13_fails():
    assert not check_words("one two three four five six seven eight nine ten eleven twelve thirteen")


def test_assert_words_raises():
    with pytest.raises(ValueError, match="12 words"):
        assert_words(
            "one two three four five six seven eight nine ten eleven twelve thirteen",
            "test",
        )


def test_resolve_string():
    assert resolve("hello", "any") == "hello"


def test_resolve_dict_path():
    assert resolve({"a": "alpha", "b": "beta"}, "b") == "beta"


def test_resolve_dict_fallback():
    result = resolve({"a": "alpha"}, "missing")
    assert result == "alpha"


def test_resolve_none():
    assert resolve(None, "x") is None


def test_shuffle_chips_deterministic():
    chips = [
        {"id": "a", "label": "A", "own_idea": False},
        {"id": "b", "label": "B", "own_idea": False},
        {"id": "own", "label": "My own idea", "own_idea": True},
    ]
    out1 = shuffle_chips(chips, "sess-1", 1)
    out2 = shuffle_chips(chips, "sess-1", 1)
    assert out1 == out2  # deterministic
    assert out1[-1]["own_idea"]  # own idea last


def test_shuffle_chips_different_session():
    chips = [
        {"id": "a", "label": "A", "own_idea": False},
        {"id": "b", "label": "B", "own_idea": False},
        {"id": "own", "label": "My own idea", "own_idea": True},
    ]
    out1 = shuffle_chips(chips, "sess-1", 1)
    out2 = shuffle_chips(chips, "sess-2", 1)
    # different sessions should not necessarily produce same order
    # but own_idea is always last in both
    assert out1[-1]["own_idea"]
    assert out2[-1]["own_idea"]


def test_build_card_input_chips():
    step = FIXTURE_TOPIC["steps"][0]
    result = build_card_input(step, "test-sess", 1)
    assert result["kind"] == "chips"
    ids = [c["id"] for c in result.get("chips", [])]
    assert "own" in ids
    assert ids[-1] == "own"  # own idea last (guess_step)


def test_build_card_input_ack():
    step = FIXTURE_TOPIC["steps"][1]
    result = build_card_input(step, "test-sess", 2)
    assert result["kind"] == "ack"
    assert result.get("chips", []) == []


def test_validate_topic_ok():
    # Must not raise
    _validate_topic(FIXTURE_TOPIC, "test-topic")


def test_validate_topic_13_word_text():
    import copy
    bad = copy.deepcopy(FIXTURE_TOPIC)
    bad["steps"][0]["text"] = "one two three four five six seven eight nine ten eleven twelve thirteen"
    with pytest.raises(ValueError):
        _validate_topic(bad, "test-topic")


def test_validate_topic_wrong_clue_count():
    import copy
    bad = copy.deepcopy(FIXTURE_TOPIC)
    bad["steps"][0]["clues"] = ["only one clue"]
    with pytest.raises(ValueError, match="3 clues"):
        _validate_topic(bad, "test-topic")


def test_validate_topic_real_content():
    """Validate the real moon-animal.json and sky-blue.json via the loader."""
    import json
    from pathlib import Path
    from app.content.loader import _validate_topic as vt

    content_dir = Path(__file__).parents[2] / "content"
    for f in content_dir.glob("*.json"):
        if f.name == "schema.json":
            continue
        data = json.loads(f.read_text(encoding="utf-8"))
        vt(data, f.stem)  # must not raise
