from __future__ import annotations

from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[2]
CODE_WRITERS = ("rules/working.md", "skills/build-step/SKILL.md", "agents/tester.md")
RULE = "A new feature folder gets its `AGENTS.md` and its `TODO.md` in the same change"


@pytest.mark.req("HR-28")
@pytest.mark.parametrize("rel", CODE_WRITERS)
def test_code_writer_gives_each_new_feature_folder_its_context_docs(rel: str) -> None:
    text = (PLUGIN / rel).read_text(encoding="utf-8")
    assert RULE in text
    assert "not into code" in text


@pytest.mark.req("HR-28")
def test_working_rules_show_both_shapes_and_name_the_lint() -> None:
    text = (PLUGIN / "rules/working.md").read_text(encoding="utf-8")
    assert "python -m devkit_lints.lint_structure" in text
    for part in ("**Bottom line:**", "## Why", "## How", "# TODO: <folder>", "| Item | Why it is open | Who decides |"):
        assert part in text, part


@pytest.mark.req("HR-28")
def test_build_step_makes_the_folder_docs_a_numbered_step() -> None:
    text = (PLUGIN / "skills/build-step/SKILL.md").read_text(encoding="utf-8")
    steps = text.split("## Steps", 1)[1].split("\n## ", 1)[0]
    step = next(line for line in steps.splitlines() if "feature folder" in line)
    assert step[0].isdigit()
    for part in ("`AGENTS.md`", "`TODO.md`", "map"):
        assert part in step, part
