"""The ste skill names the modes, the profiles of the checker and the vocabulary limit."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from devkit_lints import ste_rules
from devkit_lints.skill_lint import frontmatter

pytestmark = pytest.mark.req("HR-08")
PLUGIN = Path(__file__).resolve().parents[2]
SKILL = PLUGIN / "skills/ste/SKILL.md"
ROW = re.compile(r"^\|\s*`([a-z-]+)`\s*\|\s*(\d+)\b", re.M)


def _text() -> str:
    return SKILL.read_text(encoding="utf-8")


def _profile_rows() -> dict[str, int]:
    table = _text().split("## Profiles", 1)[1].split("\n## ", 1)[0]
    return {name: int(limit) for name, limit in ROW.findall(table)}


def test_frontmatter_names_the_skill_and_when_to_use_it() -> None:
    fm = frontmatter(SKILL)
    assert fm["name"] == "ste"
    assert "Use when" in str(fm["description"])


def test_profile_table_equals_the_checker_profiles() -> None:
    assert _profile_rows() == ste_rules.PROFILES


def test_three_modes_are_named() -> None:
    modes = _text().split("## Modes", 1)[1].split("\n## ", 1)[0]
    for mode in ("Write", "Rewrite", "Audit"):
        assert f"**{mode}**" in modes


def test_at_most_three_vocabularies_and_three_passes() -> None:
    text = _text()
    assert "at most 3 vocabularies" in text
    assert "at most 3 passes" in text


def test_routing_names_each_vocabulary_file() -> None:
    text = _text()
    for number in range(1, ste_rules.VOCABULARY_COUNT + 1):
        assert ste_rules.vocabulary_file(number).name in text


def test_checker_step_uses_the_module_and_the_fallback_message() -> None:
    text = _text()
    assert "python -m devkit_lints.ste_check" in text
    assert "Checker not run" in text


def test_report_and_audit_rules_are_present() -> None:
    text = _text()
    assert "**STE report**" in text
    assert "Never change the supplied text in Audit mode" in text


def test_each_eval_case_names_the_skill() -> None:
    for case in ("ste-trigger", "ste-audit"):
        graders = "\n".join(p.read_text(encoding="utf-8") for p in (PLUGIN / "evals" / case / "graders").glob("*.md"))
        assert re.search(r'ste["\')]', graders), case
        assert (PLUGIN / "evals" / case / "prompt.md").is_file()
