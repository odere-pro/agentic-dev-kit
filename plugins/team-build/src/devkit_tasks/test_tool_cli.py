from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from devkit_tasks import cli
from devkit_tasks.runners import system_git, system_run

pytestmark = pytest.mark.req("SO-05")

GIT = ["git", "-c", "user.name=t", "-c", "user.email=t" + "@" + "example.invalid", "-c", "commit.gpgsign=false"]
PY = sys.executable
PROFILE = f"""# Team profile

## Lanes

| Lane | Builder agent | Gate command |
|---|---|---|
| code | developer | `{PY} -c "print('gate ok')"` |
| docs | document-author | `<command>` |
| qa | qa | `{PY} -c "import sys; sys.exit(3)"` |

## Gates

| Gate | Command | Proof |
|---|---|---|
| tests | `{PY} -c "print('tests ok')"` | exit code 0 |
| piped | `make test \\| tee log` | exit code 0 |

## Red lines

| Line | Rule | Proof command |
|---|---|---|
| RL-1 | No network. | `{PY} -c "print('line ok')"` |

## Log command

Give the command.

```text
{PY} -c "import sys; print('log', sys.argv[1])"
```
"""


def _main(root: Path, *argv: str) -> int:
    return cli.main([argv[0], "--root", str(root), *argv[1:]], git=system_git, shell=system_run)


def _repo(tmp_path: Path) -> Path:
    subprocess.run([*GIT, "init", "-q", "-b", "main"], cwd=tmp_path, check=True)
    (tmp_path / "plan").mkdir()
    (tmp_path / "plan/TASKS.md").write_text("# Tasks\n", encoding="utf-8")
    (tmp_path / "app.py").write_text("x = 1\n", encoding="utf-8")
    subprocess.run([*GIT, "add", "."], cwd=tmp_path, check=True)
    subprocess.run([*GIT, "commit", "-q", "-m", "init"], cwd=tmp_path, check=True)
    return tmp_path


def _head(root: Path) -> str:
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()


def test_print_saves_the_state_and_lists_dirty_committed_and_named_files(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _repo(tmp_path)
    state = "plan/.team-run/plan-state.txt"
    first_head = _head(root)
    argv = ["print", "--state", state, "--version", "4", "--pending", "after a replan", "--save"]
    assert _main(root, *argv, "--", "plan/TASKS.md", "docs/none.md") == 0
    first = capsys.readouterr().out.splitlines()
    assert first[0] == f"HEAD {first_head}"
    assert first[-1] == "FILE gone docs/none.md"
    assert (root / state).read_text(encoding="utf-8").splitlines()[:2] == ["VERSION 4", "PENDING after a replan"]
    (root / "app.py").write_text("x = 2\n", encoding="utf-8")
    subprocess.run([*GIT, "commit", "-q", "-am", "edit"], cwd=root, check=True)
    (root / "it's.py").write_text("y = 1\n", encoding="utf-8")
    assert _main(root, "print", "--state", state, "--base", first_head, "--", "plan/TASKS.md") == 0
    second = capsys.readouterr().out.splitlines()
    assert second[0] == "SAVED VERSION 4"
    assert "COMMITTED app.py" in second
    assert any(line.startswith("DIRTY ") and line.endswith(" it's.py") for line in second)
    assert any(line.startswith("DIRTY ") and line.endswith(" plan/.team-run/plan-state.txt") for line in second)


def test_print_lists_a_renamed_file_once_by_its_new_name(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = _repo(tmp_path)
    subprocess.run([*GIT, "mv", "app.py", "main.py"], cwd=root, check=True)
    assert _main(root, "print") == 0
    dirty = [line for line in capsys.readouterr().out.splitlines() if line.startswith("DIRTY ")]
    assert len(dirty) == 1 and dirty[0].endswith(" main.py")


def test_print_outside_a_repo_gives_head_none(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _main(tmp_path, "print", "--", "a.md") == 0
    assert capsys.readouterr().out == "HEAD none\nFILE gone a.md\n"


def test_write_makes_the_folder_and_appends_lines_that_start_with_a_dash(tmp_path: Path) -> None:
    assert _main(tmp_path, "write", "--", "plan/LOG.md", "## Plan version 4", "it's ok") == 0
    assert _main(tmp_path, "write", "--append", "--", "plan/LOG.md", "- T1: blocked") == 0
    assert (tmp_path / "plan/LOG.md").read_text(encoding="utf-8") == "## Plan version 4\nit's ok\n- T1: blocked\n"
    assert _main(tmp_path, "write", "--", "plan/LOG.md", "new") == 0
    assert (tmp_path / "plan/LOG.md").read_text(encoding="utf-8") == "new\n"


@pytest.mark.parametrize(
    ("argv", "code", "last"),
    [
        (["run-gate", "--lane", "code"], 0, "PASS gate code: "),
        (["run-gate", "--lane", "qa"], 1, "FAIL gate qa: "),
        (["run-gate", "--gate", "tests"], 0, "PASS gate tests: "),
        (["run-proof", "--line", "RL-1"], 0, "PASS proof RL-1: "),
        (["run-log", "owner approval: after the plan"], 0, "PASS log: "),
    ],
)
def test_run_commands_run_the_profile_command_without_a_shell(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], argv: list[str], code: int, last: str
) -> None:
    (tmp_path / "PROFILE.md").write_text(PROFILE, encoding="utf-8")
    assert _main(tmp_path, *argv, "--profile", "PROFILE.md") == code
    lines = capsys.readouterr().out.splitlines()
    assert lines[-1].startswith(last)


def test_run_log_passes_the_text_as_one_argument(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "PROFILE.md").write_text(PROFILE, encoding="utf-8")
    assert _main(tmp_path, "run-log", "owner approval: $(touch x)", "--profile", "PROFILE.md") == 0
    assert capsys.readouterr().out.splitlines()[0] == "log owner approval: $(touch x)"
    assert not (tmp_path / "x").exists()


def test_run_log_skips_an_empty_log_section(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "PROFILE.md").write_text("## Log command\n\n```text\n<command>\n```\n", encoding="utf-8")
    assert _main(tmp_path, "run-log", "x", "--profile", "PROFILE.md") == 0
    assert capsys.readouterr().out == "SKIP log: the profile has no log command\n"


@pytest.mark.parametrize(
    ("argv", "message"),
    [
        (["run-gate", "--lane", "docs"], "## Lanes row 'docs' has no command in one code span"),
        (["run-gate", "--lane", "ops"], "## Lanes has no row 'ops'"),
        (["run-gate", "--gate", "piped"], "gate piped: 'make test | tee log' holds a pipe or a redirect (|)"),
        (["run-proof", "--line", "RL-1", "--timeout", "0"], "timeout 0.0 is not above 0"),
    ],
)
def test_run_commands_refuse_bad_input_with_exit_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], argv: list[str], message: str
) -> None:
    (tmp_path / "PROFILE.md").write_text(PROFILE, encoding="utf-8")
    assert _main(tmp_path, *argv, "--profile", "PROFILE.md") == 2
    assert message in capsys.readouterr().out


def test_run_gate_without_a_profile_file_exits_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _main(tmp_path, "run-gate", "--lane", "code", "--profile", "none.md") == 2
    assert "cannot read the profile" in capsys.readouterr().out


def test_a_profile_without_the_table_exits_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "PROFILE.md").write_text("# Profile\n", encoding="utf-8")
    assert _main(tmp_path, "run-proof", "--line", "RL-1", "--profile", "PROFILE.md") == 2
    assert "the profile has no table under ## Red lines" in capsys.readouterr().out


def test_run_gives_the_exit_code_of_the_project_command(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _main(tmp_path, "run", f"{PY} -c \"import sys; print('hi'); sys.exit(5)\"") == 5
    assert capsys.readouterr().out.splitlines()[0] == "hi"
    assert _main(tmp_path, "run", "make one | tee log") == 2
    assert "holds a pipe or a redirect (|)" in capsys.readouterr().out
