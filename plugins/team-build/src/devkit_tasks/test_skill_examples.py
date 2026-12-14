from __future__ import annotations

import io
import re
from contextlib import redirect_stdout
from pathlib import Path

import pytest

from devkit_tasks import cli
from devkit_tasks.blocked import entry
from devkit_tasks.tasks import parse

pytestmark = pytest.mark.req("R5-S7")

PLUGIN = Path(__file__).resolve().parents[2]
EXAMPLE = PLUGIN / "skills/team-run/examples/solo-run.md"
TASK_FILE = PLUGIN / "skills/team-run/examples/task-file.md"
FIXTURE = """| id | title | files | acceptance commands | status |
|---|---|---|---|---|
| T1 | Read the new type | `reader.py` | `test -d .`; `true` | open |
| T2 | Show the new type | `report.py` | `true`; `echo no report; false` | open |
"""
STEPS = (
    ("next",),
    ("check", "T1"),
    ("done", "T1"),
    ("next",),
    ("check", "T2"),
)


def _transcript(root: Path) -> str:
    blocks = []
    for step in STEPS:
        out = io.StringIO()
        with redirect_stdout(out):
            code = cli.main([*step, "--tasks", "TASKS.md", "--root", str(root)])
        shown = " ".join(step)
        blocks.append(f"$ python3 -m devkit_tasks {shown} --tasks TASKS.md\n{out.getvalue()}exit {code}")
    return "\n\n".join(blocks)


def test_the_example_holds_the_task_file_and_the_real_output_of_the_commands(tmp_path: Path) -> None:
    (tmp_path / "TASKS.md").write_text(FIXTURE, encoding="utf-8")
    text = EXAMPLE.read_text(encoding="utf-8")
    assert f"```text\n{FIXTURE}```" in text
    assert f"```text\n{_transcript(tmp_path)}\n```" in text


def test_the_commands_of_the_example_change_the_fixture_as_the_example_says(tmp_path: Path) -> None:
    (tmp_path / "TASKS.md").write_text(FIXTURE, encoding="utf-8")
    _transcript(tmp_path)
    rows = (tmp_path / "TASKS.md").read_text(encoding="utf-8").splitlines()
    assert rows[2].endswith("| done |")
    assert rows[3].endswith("| open |")


def _fences(path: Path) -> list[str]:
    return re.findall(r"```text\n(.*?)\n```", path.read_text(encoding="utf-8"), re.DOTALL)


def test_the_task_file_example_parses_into_its_two_tasks() -> None:
    tasks = parse(_fences(TASK_FILE)[0] + "\n")
    assert [(t.id, t.status) for t in tasks] == [("T1", "done"), ("T2", "open")]
    assert tasks[1].commands == ("uv run pytest -k report", "make lint")


def test_the_task_file_example_shows_the_real_blocked_line() -> None:
    assert _fences(TASK_FILE)[1] == entry("T2", [1, 0], "the report needs a design change")
