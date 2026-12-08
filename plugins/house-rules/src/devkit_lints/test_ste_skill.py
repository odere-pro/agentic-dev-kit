"""The ste skill names the modes, the profiles of the checker and the vocabulary limit."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from devkit_lints import ste_check, ste_commit, ste_rules, ste_source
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


EXAMPLES = SKILL.parent / "references/examples.md"
RULES_FILE = SKILL.parent / "references/rules.md"
SECTION = re.compile(r"^## (.+)$", re.M)
PROFILE_LINE = re.compile(r"^Profile: ([a-z-]+)$", re.M)
KIND_LINE = re.compile(r"^Kind: ([a-z]+)$", re.M)
POINTER = re.compile(r"See rules\.md (B\.\d)\b")
FENCE = re.compile(r"^```[a-z]*\n(.*?)^```$", re.M | re.S)
SUFFIXES = {"python": "py", "typescript": "ts"}


def _sections() -> dict[str, str]:
    parts = SECTION.split(EXAMPLES.read_text(encoding="utf-8"))
    return dict(zip(parts[1::2], parts[2::2], strict=True))


def _after_text(body: str) -> str | None:
    if "After:" not in body:
        return None
    match = FENCE.search(body.split("After:", 1)[1])
    return match.group(1) if match else None


def _after_findings(body: str) -> list[ste_check.Finding]:
    profile = PROFILE_LINE.search(body)
    kind = KIND_LINE.search(body)
    after = _after_text(body)
    assert profile and kind and after is not None
    if kind.group(1) == "commit":
        return ste_commit.check_message(after)
    if kind.group(1) in SUFFIXES:
        return ste_source.check_source(after, SUFFIXES[kind.group(1)], profile.group(1))
    return ste_check.scan(after, profile.group(1))


def test_examples_file_turns_off_the_style_lint() -> None:
    assert EXAMPLES.read_text(encoding="utf-8").startswith("<!-- lint-style: off ")


def test_each_profile_has_an_example_or_a_pointer_to_the_rules() -> None:
    rules = RULES_FILE.read_text(encoding="utf-8")
    covered = set()
    for body in _sections().values():
        match = PROFILE_LINE.search(body)
        if match and (_after_text(body) is not None or POINTER.search(body)):
            covered.add(match.group(1))
        pointer = POINTER.search(body)
        if pointer:
            assert f"## {pointer.group(1)} " in rules
    assert covered == set(ste_rules.PROFILES)


def test_each_example_names_a_known_profile_and_a_known_kind() -> None:
    for name, body in _sections().items():
        profile = PROFILE_LINE.search(body)
        assert profile and profile.group(1) in ste_rules.PROFILES, name
        if _after_text(body) is not None:
            kind = KIND_LINE.search(body)
            assert kind and kind.group(1) in {"markdown", "commit", *SUFFIXES}, name
            assert "Before:" in body and "Rules: SD-" in body, name


def test_after_texts_have_no_checker_finding() -> None:
    for name, body in _sections().items():
        if _after_text(body) is not None:
            assert _after_findings(body) == [], name


def test_examples_cover_the_requested_cases() -> None:
    names = " ".join(_sections())
    for needle in (
        "readme",
        "runbook",
        "adr",
        "Python",
        "TypeScript",
        "docstring",
        "commit",
        "pull request",
        "error message",
        "do not change: code block",
        "do not change: quoted text",
        "ask first",
    ):
        assert needle in names, needle
