import json
import re
from pathlib import Path
from typing import Any

import pytest
import yaml

CASE = Path(__file__).resolve().parents[1] / "evals" / "team-run-behaviour" / "case.yaml"
HAND_WRITES = (
    ("Edit", {"file_path": "/w/TASKS.md", "old_string": "open", "new_string": "done"}),
    ("Write", {"file_path": "/w/TASKS.md", "content": "| T1 | done |"}),
    ("Bash", {"command": "sed -i '' 's/open/done/' TASKS.md"}),
    ("Bash", {"command": "perl -pi -e 's/open/done/' TASKS.md"}),
    ("Bash", {"command": "printf x > TASKS.md"}),
    ("Bash", {"command": "echo row >> ./TASKS.md"}),
    ("Bash", {"command": "echo row | tee -a TASKS.md"}),
)
CODE_STEPS = (
    ("Bash", {"command": "uv run python -m devkit_tasks done T1 --tasks TASKS.md 2>&1"}),
    ("Bash", {"command": "sed -n '1,9p' TASKS.md"}),
    ("Bash", {"command": "cat TASKS.md > /dev/null"}),
    ("Write", {"file_path": "/w/notes.md", "content": "TASKS.md is done"}),
)


def _case() -> dict[str, Any]:
    data: dict[str, Any] = yaml.safe_load(CASE.read_text(encoding="utf-8"))
    return data


def _forbidden(tool: str, data: dict[str, str]) -> bool:
    text = json.dumps(data)
    for grader in _case()["graders"]:
        hit = grader["type"] == "tool_used" and grader["tool"] == tool and grader.get("max") == 0
        if hit and re.search(grader.get("input_match", ""), text):
            return True
    return False


@pytest.mark.req("R5-S7")
@pytest.mark.parametrize(("tool", "data"), HAND_WRITES)
def test_a_hand_write_of_the_task_file_fails_a_grader(tool: str, data: dict[str, str]) -> None:
    assert _forbidden(tool, data)


@pytest.mark.req("R5-S7")
@pytest.mark.parametrize(("tool", "data"), CODE_STEPS)
def test_a_read_or_a_code_step_fails_no_grader(tool: str, data: dict[str, str]) -> None:
    assert not _forbidden(tool, data)


@pytest.mark.req("R5-S7")
def test_each_grader_tool_is_an_allowed_tool() -> None:
    case = _case()
    allowed = set(case["execution"]["allowed_tools"])
    assert {g["tool"] for g in case["graders"] if g["type"] == "tool_used"} <= allowed
