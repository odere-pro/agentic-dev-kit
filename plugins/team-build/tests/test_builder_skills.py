from __future__ import annotations

import re
from pathlib import Path

import pytest

pytestmark = pytest.mark.req("TB-40")

AGENTS = Path(__file__).resolve().parents[1] / "agents"
BUILDERS = ("worker", "developer", "document-author")
NO_SKILL = ("collector", "designer", "orchestrator", "product-manager")
WRITE_TOOLS = {"Write", "Edit"}
READ_ONLY = ("collector", "engineering-manager", "privacy-officer", "product-manager", "qa")


def _tools(name: str) -> set[str]:
    found = re.search(r"^tools: (.+)$", (AGENTS / f"{name}.md").read_text(encoding="utf-8"), re.M)
    assert found
    return {tool.strip() for tool in found.group(1).split(",")}


@pytest.mark.parametrize("name", BUILDERS)
def test_each_builder_can_load_a_skill(name: str) -> None:
    assert "Skill" in _tools(name)


@pytest.mark.parametrize("name", NO_SKILL)
def test_a_role_that_writes_no_project_code_gets_no_skill_tool(name: str) -> None:
    assert "Skill" not in _tools(name)


@pytest.mark.parametrize("name", READ_ONLY)
def test_a_read_only_role_gets_no_write_tool(name: str) -> None:
    assert not WRITE_TOOLS & _tools(name)


@pytest.mark.parametrize("name", ["worker", "developer"])
def test_a_code_builder_picks_a_skill_before_it_writes_and_says_how_to_run_its_commands(name: str) -> None:
    body = (AGENTS / f"{name}.md").read_text(encoding="utf-8")
    steps = body.split("## Steps", 1)[1].split("## Rules", 1)[0]
    assert steps.index("skill") < steps.index("Write the test")
    assert "`<task commands> run '<command>'`" in body.split("## Rules", 1)[1]
    assert "command of a skill" in body
