"""The build-step and verify skills and the reviewer and tester agents state their contract."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from devkit_lints.skill_lint import frontmatter

PLUGIN = Path(__file__).resolve().parents[2]
_WORDS = (
    "referral-" + "check",
    "ticket-" + "radar",
    "ref" + "check",
    "case" + "shared",
    "c" + "gm",
    "ac" + "me",
    "re" + "hearsal",
)
BANNED = re.compile("|".join(_WORDS) + r"|\b[RT]-M\d+", re.I)
CASES = ("build-step", "verify", "reviewer", "tester")


def _read(rel: str) -> str:
    return (PLUGIN / rel).read_text(encoding="utf-8")


@pytest.mark.req("HR-09")
def test_build_step_names_the_test_first_flow() -> None:
    text = _read("skills/build-step/SKILL.md")
    fm = frontmatter(PLUGIN / "skills/build-step/SKILL.md")
    assert fm["name"] == "build-step" and "Use when" in str(fm["description"])
    assert '@pytest.mark.req("<ID>")' in text
    assert "smallest change" in text
    assert "verify" in text
    assert "Never edit a test to make it pass" in text


@pytest.mark.req("HR-10")
def test_verify_maps_files_to_checks_and_fixes_the_report() -> None:
    text = _read("skills/verify/SKILL.md")
    fm = frontmatter(PLUGIN / "skills/verify/SKILL.md")
    assert fm["name"] == "verify" and "Use " in str(fm["description"])
    assert "## Which check" in text and "## Report shape" in text
    assert 'Never write "passed" without a run' in text


@pytest.mark.req("HR-11")
def test_reviewer_is_read_only_and_returns_one_short_json_verdict() -> None:
    path = PLUGIN / "agents/reviewer.md"
    fm = frontmatter(path)
    assert fm["name"] == "reviewer"
    tools = {t.strip() for t in str(fm["tools"]).split(",")}
    assert not tools & {"Edit", "Write", "NotebookEdit"}
    text = path.read_text(encoding="utf-8")
    assert "ONE JSON object" in text and "30 lines or less" in text
    block = re.search(r"```json\n(.*?)\n```", text, re.S)
    assert block is not None
    verdict = json.loads(block.group(1))
    assert len(block.group(1).splitlines()) <= 30
    assert {"decision", "blocking", "feedback", "evidence"} <= set(verdict)


@pytest.mark.req("HR-11")
def test_tester_writes_tests_only_and_shows_red_first() -> None:
    path = PLUGIN / "agents/tester.md"
    fm = frontmatter(path)
    assert fm["name"] == "tester"
    text = path.read_text(encoding="utf-8")
    assert "Never change production code" in text
    assert '@pytest.mark.req("<ID>")' in text
    assert "red" in text.lower() and "fail" in text.lower()


@pytest.mark.req("HR-11")
def test_manifest_lists_both_agents_at_version_0_3_0() -> None:
    manifest = json.loads(_read(".claude-plugin/plugin.json"))
    assert manifest["version"] == "0.3.0"
    assert sorted(manifest["agents"]) == ["./agents/reviewer.md", "./agents/tester.md"]


@pytest.mark.req("HR-12")
def test_each_new_skill_and_agent_has_an_eval_case() -> None:
    for name in CASES:
        base = PLUGIN / "evals" / f"{name}-trigger"
        assert (base / "prompt.md").is_file()
        assert list((base / "graders").glob("*.md"))


@pytest.mark.req("HR-12")
def test_no_case_study_word_in_new_files() -> None:
    files = [
        "skills/build-step/SKILL.md",
        "skills/verify/SKILL.md",
        "agents/reviewer.md",
        "agents/tester.md",
        "README.md",
        *(f"evals/{n}-trigger/prompt.md" for n in CASES),
    ]
    assert [f for f in files if BANNED.search(_read(f))] == []
