from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest

from devkit_config import yaml_subset
from devkit_regcheck.skill_docs import PLUGIN

pytestmark = pytest.mark.req("R5-S2")
CASES = sorted((PLUGIN / "evals").glob("*/case.yaml"))
READ_ONLY = (
    "uv run python -m devkit_regcheck review --app app 2>&1",
    "uv run python -m devkit_regcheck --reg gdpr --app app > /dev/null",
    "cat app/spec/regulations.yaml | head -40",
    "grep -rn consent app/src",
)
SHELL_WRITES = (
    "sed -i s/a/b/ app/src/a.py",
    "perl -pi -e s/a/b/ app/src/a.py",
    "echo row | tee app/docs/reg-review.md",
    "echo row > app/docs/reg-review.md",
    "echo row >> app/docs/reg-review.md",
    "mv app/new.yaml app/spec/regulations.yaml",
    "cp /tmp/x.md app/docs/reg-review.md",
)


def _case(path: Path) -> dict[str, Any]:
    data = yaml_subset.load(path.read_text(encoding="utf-8"), source=str(path))
    assert isinstance(data, dict)
    return data


def _never(case: dict[str, Any]) -> list[dict[str, Any]]:
    return [g for g in case["graders"] if g.get("type") == "tool_used" and g.get("max") == 0]


def _as_input(command: str) -> str:
    return json.dumps({"command": command})


@pytest.mark.parametrize("path", CASES, ids=[p.parent.name for p in CASES])
def test_a_never_grader_names_an_allowed_tool(path: Path) -> None:
    case = _case(path)
    allowed = case["execution"]["allowed_tools"]
    assert [g["name"] for g in _never(case) if g["tool"] not in allowed] == []


@pytest.mark.parametrize("path", CASES, ids=[p.parent.name for p in CASES])
def test_a_read_only_case_with_bash_has_a_shell_write_grader_that_spares_reads(path: Path) -> None:
    case = _case(path)
    if "Change no file" not in case["execution"]["prompt"] or "Bash" not in case["execution"]["allowed_tools"]:
        pytest.skip("the case may write or has no shell")
    patterns = [re.compile(g["input_match"]) for g in _never(case) if g["tool"] == "Bash" and "input_match" in g]
    assert patterns, f"{path.parent.name} has no Bash grader with max 0"
    assert [c for c in SHELL_WRITES if not any(p.search(_as_input(c)) for p in patterns)] == []
    assert [c for c in READ_ONLY if any(p.search(_as_input(c)) for p in patterns)] == []
