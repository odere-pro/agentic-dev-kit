from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from devkit_tasks.fingerprint import compare, take
from devkit_tasks.runners import TIMEOUT_CODE, Ran, system_git, system_shell

pytestmark = pytest.mark.req("R5-S7")

GIT = ["git", "-c", "user.name=t", "-c", "user.email=t" + "@" + "example.invalid", "-c", "commit.gpgsign=false"]


def _git(root: Path, *args: str) -> None:
    subprocess.run([*GIT, *args], cwd=root, check=True, capture_output=True)


def _repo(root: Path) -> Path:
    _git(root, "init", "-q")
    (root / "TASKS.md").write_text("tasks\n", encoding="utf-8")
    (root / "a.py").write_text("a\n", encoding="utf-8")
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "first")
    return root


def test_a_real_repo_shows_a_dirty_file_a_new_commit_and_a_task_edit(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    tasks = root / "TASKS.md"
    saved = take(root, tasks, system_git, frozenset())
    assert compare(saved, take(root, tasks, system_git, frozenset())).files == ()

    (root / "a.py").write_text("changed\n", encoding="utf-8")
    (root / "new.py").write_text("n\n", encoding="utf-8")
    dirty = compare(saved, take(root, tasks, system_git, frozenset()))
    assert dirty.files == ("a.py", "new.py")
    assert dirty.head is None

    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "second")
    tasks.write_text("edited\n", encoding="utf-8")
    moved = compare(saved, take(root, tasks, system_git, frozenset()))
    assert moved.head is not None
    assert moved.tasks is True


def test_a_folder_without_git_has_no_head_and_no_files(tmp_path: Path) -> None:
    (tmp_path / "TASKS.md").write_text("t", encoding="utf-8")
    now = take(tmp_path, tmp_path / "TASKS.md", system_git, frozenset())
    assert (now.head, dict(now.files)) == ("none", {})


def test_shell_returns_the_exit_code_of_the_command(tmp_path: Path) -> None:
    assert system_shell("exit 3", tmp_path, 10).code == 3
    assert system_shell("test -d .", tmp_path, 10).code == 0


def test_shell_runs_from_the_root(tmp_path: Path) -> None:
    (tmp_path / "marker").write_text("x", encoding="utf-8")
    assert system_shell("test -f marker", tmp_path, 10).code == 0


def test_shell_keeps_stdout_and_stderr(tmp_path: Path) -> None:
    assert system_shell("echo out; echo err >&2; exit 1", tmp_path, 10) == Ran(1, "out\nerr\n")


def test_shell_stops_a_command_at_the_timeout_with_code_124(tmp_path: Path) -> None:
    ran = system_shell("echo started; tail -f /dev/null", tmp_path, 0.2)
    assert ran.code == TIMEOUT_CODE == 124
    assert ran.output.splitlines() == ["started", "timed out after 0.2 s"]
