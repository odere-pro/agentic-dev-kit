from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import pytest

from devkit_tasks import drift

pytestmark = pytest.mark.req("SO-05")


def _git(args: Sequence[str], root: Path) -> str:
    answers = {
        "rev-parse": "abc1234def\n",
        "status": "R  new.py\0old.py\0?? b.py\0",
        "diff": "c.py\0",
        "hash-object": "h1\n",
    }
    return answers.get(args[0], "")


def test_take_print_writes_the_head_lines_and_returns_saved_and_body(tmp_path: Path) -> None:
    (tmp_path / "b.py").write_text("x\n", encoding="utf-8")
    state = tmp_path / "s/state.txt"
    lines = drift.take_print(tmp_path, _git, ["b.py", "gone.md"], state, "0000000", ["VERSION 2"])
    assert lines == [
        "HEAD abc1234def",
        "DIRTY gone new.py",
        "DIRTY h1 b.py",
        "COMMITTED c.py",
        "FILE h1 b.py",
        "FILE gone gone.md",
    ]
    assert state.read_text(encoding="utf-8").splitlines() == ["VERSION 2", *lines]
    again = drift.take_print(tmp_path, _git, [], state, "", [])
    assert again[0] == "SAVED VERSION 2"


def test_the_same_head_lists_no_commit(tmp_path: Path) -> None:
    assert drift.body_lines(tmp_path, _git, [], "abc1234def") == [
        "HEAD abc1234def",
        "DIRTY gone new.py",
        "DIRTY gone b.py",
    ]
