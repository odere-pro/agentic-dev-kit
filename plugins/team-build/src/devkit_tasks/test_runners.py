from __future__ import annotations

import os
import re
import select
import subprocess
import sys
from pathlib import Path

import pytest

from devkit_tasks.fingerprint import compare, take
from devkit_tasks.runners import (
    TIMEOUT_CODE,
    CommandError,
    Ran,
    Step,
    run_steps,
    split_command,
    system_git,
    system_run,
)

pytestmark = pytest.mark.req("R5-S7")
PY = sys.executable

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


def test_run_returns_the_exit_code_of_the_command(tmp_path: Path) -> None:
    assert system_run(f'{PY} -c "import sys; sys.exit(3)"', tmp_path, 10).code == 3
    assert system_run("test -d .", tmp_path, 10).code == 0


def test_run_runs_from_the_root(tmp_path: Path) -> None:
    (tmp_path / "marker").write_text("x", encoding="utf-8")
    assert system_run("test -f marker", tmp_path, 10).code == 0


def test_run_keeps_stdout_and_stderr(tmp_path: Path) -> None:
    code = "import sys; print('out', flush=True); print('err', file=sys.stderr); sys.exit(1)"
    assert system_run(f'{PY} -c "{code}"', tmp_path, 10) == Ran(1, "out\nerr\n")


@pytest.mark.req("SO-05")
def test_run_runs_the_parts_in_order_and_stops_at_the_first_failure(tmp_path: Path) -> None:
    ran = system_run("mkdir a && test -d a ; test -d b && mkdir c", tmp_path, 10)
    assert ran.code == 1
    assert (tmp_path / "a").is_dir()
    assert not (tmp_path / "c").exists()


@pytest.mark.req("SO-05")
def test_run_takes_leading_settings_as_the_environment(tmp_path: Path) -> None:
    code = "import os, sys; sys.exit(0 if os.environ['MODE'] == 'a b' else 1)"
    assert system_run(f"MODE='a b' {PY} -c \"{code}\"", tmp_path, 10).code == 0


@pytest.mark.req("SO-05")
def test_run_of_a_missing_program_gives_127(tmp_path: Path) -> None:
    assert system_run("no-such-program-x", tmp_path, 10) == Ran(127, "no-such-program-x: not found\n")


@pytest.mark.req("SO-05")
@pytest.mark.parametrize(
    ("command", "words"),
    [
        ("make test | tee log", "a pipe or a redirect"),
        ("make test > log", "a pipe or a redirect"),
        ("make test 2>&1", "a pipe or a redirect"),
        ("make test &", "a pipe or a redirect"),
        ("echo $(date)", "$(...) or a backtick"),
        ("make test || true", "a pipe or a redirect"),
        ("make 'test", "does not parse"),
        ("make test &&", "an empty part"),
        ("A=1", "an empty part"),
    ],
)
def test_a_command_with_shell_syntax_is_refused(tmp_path: Path, command: str, words: str) -> None:
    with pytest.raises(CommandError, match=re.escape(words)):
        split_command(command)
    assert system_run(command, tmp_path, 10).code == 2


@pytest.mark.req("SO-05")
def test_split_command_gives_argv_lists_and_settings() -> None:
    assert split_command("A=1 make check ARGS='-k x' ; uv run pytest -q") == (
        Step(("make", "check", "ARGS=-k x"), (("A", "1"),)),
        Step(("uv", "run", "pytest", "-q"), ()),
    )


def test_run_stops_a_command_at_the_timeout_with_code_124(tmp_path: Path) -> None:
    ran = system_run("sleep 30", tmp_path, 0.05)
    assert TIMEOUT_CODE == 124
    assert ran == Ran(124, "timed out after 0.05 s\n")


def test_run_keeps_the_output_from_before_the_timeout(tmp_path: Path) -> None:
    os.mkfifo(tmp_path / "printed")
    printed = os.open(tmp_path / "printed", os.O_RDWR)
    times = iter([0.0, 600.0])

    def clock() -> float:
        now = next(times)
        if now:
            assert select.select([printed], [], [], 60)[0], "the child did not print in 60 s"
        return now

    tell = "open('printed', 'w').write('x')"
    code = f"import time; print('started', flush=True); {tell}; time.sleep(30); print('finished')"
    try:
        ran = run_steps(split_command(f'{PY} -c "{code}"'), tmp_path, 600, clock)
    finally:
        os.close(printed)
    assert ran == Ran(124, "started\ntimed out after 600 s\n")
