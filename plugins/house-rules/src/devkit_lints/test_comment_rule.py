from __future__ import annotations

from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[2]
CODE_WRITERS = ("rules/working.md", "skills/build-step/SKILL.md", "agents/tester.md")
HANDLING = ("do the work", "move the text", "TODO.md", "delete the comment")
NEW_HOMES = ("folder `AGENTS.md`", "ADR", "`description=`")


@pytest.mark.req("HR-26")
@pytest.mark.parametrize("rel", CODE_WRITERS)
def test_code_writer_forbids_comments_and_docstrings_and_names_the_ways_out(rel: str) -> None:
    text = (PLUGIN / rel).read_text(encoding="utf-8")
    assert "Do not add comments or docstrings in code" in text
    assert "directive" in text.lower()
    assert "to a docstring" not in text
    assert "Docstrings, tool directives" not in text
    for phrase in HANDLING + NEW_HOMES:
        assert phrase in text, f"{rel} lacks {phrase!r}"


@pytest.mark.req("HR-26")
def test_working_rules_name_the_python_lint_as_the_check() -> None:
    text = (PLUGIN / "rules/working.md").read_text(encoding="utf-8")
    assert "python -m devkit_lints.lint_code" in text
    assert "owner or a ticket" in text


@pytest.mark.req("HR-26")
def test_reviewer_flags_a_new_comment_or_docstring_in_code() -> None:
    text = (PLUGIN / "agents/reviewer.md").read_text(encoding="utf-8")
    assert "Comments:" in text and "tool directive" in text
    assert "docstring" in text and "not a docstring" not in text
