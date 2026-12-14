from __future__ import annotations

import subprocess
from collections.abc import Sequence
from pathlib import Path

import pytest

from devkit_tasks import cli
from devkit_tasks.runners import Ran, system_git

pytestmark = pytest.mark.req("R5-S7")

TASKS = """| id | title | files | acceptance commands | status |
|---|---|---|---|---|
| T1 | First | `a.py` | `make one` | open |
"""


GIT = ["git", "-c", "user.name=t", "-c", "user.email=t" + "@" + "example.invalid", "-c", "commit.gpgsign=false"]


def _git(args: Sequence[str], root: Path) -> str:
    return "abc1234" if list(args) == ["rev-parse", "HEAD"] else ""


def _run(root: Path, *argv: str, code: int = 0) -> int:
    def runner(command: str, cwd: Path, timeout: float) -> Ran:
        return Ran(code)

    return cli.main([*argv, "--root", str(root)], git=_git, shell=runner)


@pytest.fixture
def root(tmp_path: Path) -> Path:
    (tmp_path / "TASKS.md").write_text(TASKS, encoding="utf-8")
    return tmp_path


def test_next_prints_the_task_and_exits_0(root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _run(root, "next") == 0
    assert capsys.readouterr().out == "id: T1\ntitle: First\ncommand: make one\n"


def test_check_and_done_follow_the_exit_codes(root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _run(root, "check", "T1", code=1) == 1
    assert _run(root, "done", "T1") == 1
    assert _run(root, "check", "T1") == 0
    assert _run(root, "done", "T1") == 0
    assert _run(root, "next") == 3
    assert capsys.readouterr().out.splitlines()[-1] == "no task is open"


def test_block_needs_the_reason_option(root: Path) -> None:
    with pytest.raises(SystemExit) as stop:
        _run(root, "block", "T1")
    assert stop.value.code == 2


def test_block_after_two_failed_rounds_exits_0(root: Path) -> None:
    _run(root, "check", "T1", code=1)
    _run(root, "check", "T1", code=1)
    assert _run(root, "block", "T1", "--reason", "no fix") == 0
    assert (root / "BLOCKED.md").is_file()


def test_changed_save_writes_the_default_state_file(root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _run(root, "changed", "--save") == 0
    assert (root / "out" / "tasks-state.json").is_file()
    assert "saved: out/tasks-state.json" in capsys.readouterr().out


def test_bad_task_file_exits_2_and_names_the_row(root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (root / "TASKS.md").write_text(TASKS.replace("| open |", "| maybe |"), encoding="utf-8")
    assert _run(root, "next") == 2
    assert "row T1" in capsys.readouterr().out


def test_unknown_id_exits_2(root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _run(root, "check", "T9") == 2
    assert "T9" in capsys.readouterr().out


def test_bad_state_file_exits_2(root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (root / "out").mkdir()
    (root / "out" / "tasks-state.json").write_text("{", encoding="utf-8")
    assert _run(root, "changed") == 2
    assert "tasks-state.json" in capsys.readouterr().out


def test_a_missing_root_exits_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _run(tmp_path / "none", "next") == 2
    assert "none" in capsys.readouterr().out


def test_tasks_and_state_options_resolve_from_the_root(root: Path) -> None:
    (root / "plan").mkdir()
    (root / "TASKS.md").rename(root / "plan" / "T.md")
    assert _run(root, "changed", "--save", "--tasks", "plan/T.md", "--state", "s.json") == 0
    assert (root / "s.json").is_file()


def test_timeout_option_reaches_the_shell_and_has_a_default(root: Path) -> None:
    seen: list[float] = []

    def runner(command: str, cwd: Path, timeout: float) -> Ran:
        seen.append(timeout)
        return Ran(0)

    cli.main(["check", "T1", "--root", str(root)], git=_git, shell=runner)
    cli.main(["check", "T1", "--root", str(root), "--timeout", "5"], git=_git, shell=runner)
    assert seen == [600.0, 5.0]


def test_a_root_in_a_subfolder_of_the_repo_maps_the_paths(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / "TASKS.md").write_text(TASKS, encoding="utf-8")
    (sub / "a.py").write_text("a\n", encoding="utf-8")
    for args in (["init", "-q"], ["add", "."], ["commit", "-q", "-m", "first"]):
        subprocess.run([*GIT, *args], cwd=tmp_path, check=True, capture_output=True)

    def passing(command: str, cwd: Path, timeout: float) -> Ran:
        return Ran(0)

    def main(*argv: str) -> None:
        cli.main([*argv, "--root", str(sub)], git=system_git, shell=passing)

    main("changed", "--save")
    (sub / "BLOCKED.md").write_text("- T9: x\n", encoding="utf-8")
    main("changed")
    (sub / "a.py").write_text("one\n", encoding="utf-8")
    main("changed", "--save")
    (sub / "a.py").write_text("two\n", encoding="utf-8")
    main("changed")
    out = capsys.readouterr().out.splitlines()
    assert out[3] == "changed: no"
    assert out[-2:] == ["changed: yes", "files: sub/a.py"]


def test_a_timeout_of_0_exits_2_and_names_the_value(root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _run(root, "check", "T1", "--timeout", "0") == 2
    assert "timeout 0.0" in capsys.readouterr().out


@pytest.mark.req("SO-05")
def test_check_refuses_a_card_with_a_pipe_and_runs_nothing(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    table = TASKS.replace("`make one`", "`make one \\| tee log`")
    (tmp_path / "TASKS.md").write_text(table, encoding="utf-8")
    calls: list[str] = []

    def runner(command: str, cwd: Path, timeout: float) -> Ran:
        calls.append(command)
        return Ran(0)

    assert cli.main(["check", "T1", "--root", str(tmp_path)], git=_git, shell=runner) == 2
    assert calls == []
    assert "T1: 'make one | tee log' holds a pipe or a redirect (|)" in capsys.readouterr().out
