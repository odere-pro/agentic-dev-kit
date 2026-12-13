from __future__ import annotations

from pathlib import Path

import pytest

from devkit_tasks.fingerprint import Fingerprint
from devkit_tasks.state import Check, State, StateError, load, save

pytestmark = pytest.mark.req("R5-S7")

PRINT = Fingerprint("h", {"a.py": "M:1"}, "t")


def test_a_missing_state_file_is_the_empty_state(tmp_path: Path) -> None:
    assert load(tmp_path / "out" / "s.json") == State(None, {}, {})


def test_state_round_trips_and_creates_the_folder(tmp_path: Path) -> None:
    path = tmp_path / "out" / "s.json"
    state = State(PRINT, {"T1": 1}, {"T1": Check(passed=False, row="r", codes=(1, 0))})
    save(path, state)
    assert load(path) == state


def test_with_check_counts_a_failed_round_and_keeps_the_old_state() -> None:
    first = State(None, {}, {})
    second = first.with_check("T1", Check(passed=False, row="r", codes=(1,)))
    third = second.with_check("T1", Check(passed=False, row="r", codes=(1,)))
    assert (first.rounds, second.rounds, third.rounds) == ({}, {"T1": 1}, {"T1": 2})


def test_a_passing_check_resets_the_round_count() -> None:
    state = State(None, {"T1": 1, "T2": 1}, {}).with_check("T1", Check(passed=True, row="r", codes=(0,)))
    assert state.rounds == {"T2": 1}
    assert state.checks["T1"].passed is True


def test_with_fingerprint_replaces_the_print() -> None:
    assert State(None, {"T1": 1}, {}).with_fingerprint(PRINT).fingerprint == PRINT


@pytest.mark.parametrize(
    "text",
    [
        "not json",
        "[]",
        '{"rounds": {"T1": "x"}}',
        '{"checks": {"T1": {"passed": 1}}}',
        '{"checks": []}',
        '{"rounds": []}',
    ],
)
def test_a_bad_state_file_names_the_path(tmp_path: Path, text: str) -> None:
    path = tmp_path / "s.json"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(StateError, match=r"s\.json"):
        load(path)
