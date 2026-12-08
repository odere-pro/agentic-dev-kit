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


def _section(title: str) -> str:
    return _text().split(f"## {title}", 1)[1].split("\n## ", 1)[0]


def test_four_modes_are_named() -> None:
    modes = _section("Modes")
    for mode in ("Write", "Rewrite", "Audit", "Fix"):
        assert f"**{mode}**" in modes


def test_targets_table_names_docs_comments_and_commits() -> None:
    targets = _text().split("## Targets", 1)[1].split("### Commit rule", 1)[0]
    for target in ("| Docs |", "| Comments |", "| Commits |"):
        assert target in targets


def test_commit_rule_amends_only_staged_free_head_with_a_message_file() -> None:
    rule = _text().split("### Commit rule", 1)[1].split("\n### ", 1)[0]
    assert "git diff --cached --quiet" in rule
    assert "git commit --amend --only -F <file>" in rule
    assert "git branch -r --contains HEAD" in rule
    assert "Never rewrite an older commit" in rule
    assert "--no-merges" in _text()


def test_allowed_tools_permit_only_the_safe_amend_form() -> None:
    tools = str(frontmatter(SKILL)["allowed-tools"])
    assert "Bash(git commit --amend --only -F*)" in tools
    assert "Bash(git commit --amend*)" not in tools
    assert "Bash(uv run python -m devkit_lints.ste_commit*)" in tools
    assert "Bash(uv run python -m devkit_lints.ste_check*)" in tools


def test_commands_fall_back_when_no_makefile_target_exists() -> None:
    text = _text()
    assert "if the Makefile has it" in text
    assert "PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m devkit_lints.ste_check" in text


def test_fix_loop_checks_code_with_same_code_and_report_counts_findings() -> None:
    text = _text()
    assert "--same-code" in _section("Targets")
    for row in ("| Files changed |", "| Findings before and after |"):
        assert row in text


@pytest.mark.parametrize(
    "path",
    [
        "skills/ste/SKILL.md",
        "README.md",
        "src/devkit_lints/ste_check.py",
        "src/devkit_lints/ste_source.py",
        "src/devkit_lints/ste_python.py",
        "src/devkit_lints/ste_commit.py",
        "src/devkit_lints/ste_same.py",
    ],
)
def test_skill_files_pass_their_own_checker(path: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert ste_check.main([str(PLUGIN / path)]) == 0, capsys.readouterr().out


def test_readme_promises_no_range_rewrite() -> None:
    readme = (PLUGIN / "README.md").read_text(encoding="utf-8")
    assert "A git range, such as" not in readme
    assert "never rewrites an older commit" in readme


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


STE_CASES = sorted((PLUGIN / "evals").glob("ste-*"))
TEST_FIXTURES = PLUGIN / "tests/fixtures/ste"


def test_ste_eval_cases_carry_the_ste_tag() -> None:
    assert len(STE_CASES) >= 12
    for case in STE_CASES:
        spec = case / "case.yaml" if (case / "case.yaml").is_file() else case / "prompt.md"
        assert re.search(r"^tags: \[[^\]]*\bste\b", spec.read_text(encoding="utf-8"), re.M), case.name


def test_eval_fixtures_equal_the_test_fixtures() -> None:
    for fixture in (p for case in STE_CASES for p in (case / "fixture").glob("*")):
        twin = TEST_FIXTURES / fixture.name
        if twin.is_file():
            assert fixture.read_bytes() == twin.read_bytes(), fixture


def test_fix_mode_uses_edit_and_changes_nothing_when_the_checker_is_clean() -> None:
    loop = _text().split("### Fix loop", 1)[1].split("\n### ", 1)[0]
    assert "use Edit for each change. Never use Write on an existing file" in _text()
    assert "When the first pass reports 0 findings, change no file" in loop


def test_session_rules_point_to_the_ste_skill() -> None:
    writing = (PLUGIN / "rules/writing.md").read_text(encoding="utf-8")
    assert "load the `ste` skill" in writing


def test_fix_mode_changes_only_reported_sentences_and_asks_for_two_readings() -> None:
    text = _text()
    assert "In Fix mode, change only the sentences that the checker reports" in text
    assert "When a modal verb in a sentence can mean *must* or *can*, ask the user" in text


def test_commit_rule_reads_fix_as_propose_and_adds_no_trailer() -> None:
    rule = _text().split("### Commit rule", 1)[1].split("\n### ", 1)[0]
    assert "A request to fix, correct or check a message is not a request to amend" in rule
    assert "Add no new trailer, such as `Co-Authored-By`" in rule


def test_session_rules_say_to_load_the_skill_before_writing() -> None:
    writing = (PLUGIN / "rules/writing.md").read_text(encoding="utf-8")
    assert "Do not write it from these rules alone" in writing


def test_fix_loop_copies_a_source_file_before_the_first_edit() -> None:
    loop = _text().split("### Fix loop", 1)[1].split("\n### ", 1)[0]
    assert "before the first edit of a source file, copy it to a temporary file" in loop
    assert "--same-code <copy> <file>" in loop


def test_fix_mode_keeps_known_abbreviations_tables_and_code_blocks() -> None:
    text = _text()
    assert "Do not expand an abbreviation that the checker accepts, such as API, CPU or JSON" in text
    assert "The checker skips tables and code blocks. In Fix mode, leave them unchanged" in text


def test_fix_mode_fixes_the_rest_and_asks_all_questions_at_the_end() -> None:
    text = _text()
    assert "Fix every other finding first" in text
    assert "ask all questions together at the end of the reply" in text


def test_the_report_is_written_when_the_reply_has_a_question() -> None:
    text = _text()
    assert "Write the report in every mode except Audit, also when the reply has a question" in text
    assert "Write the report, then ask all questions together at the end of the reply" in text


def test_level_2_profiles_must_read_the_rules_before_the_text() -> None:
    text = _text()
    assert "For a level 2 profile, read `references/rules.md` before you write the text" in text
    assert "The 10 core rules are not sufficient for level 2" in text


def test_the_check_by_hand_gives_a_rule_id_for_each_finding_type() -> None:
    text = _text()
    for rule in ("SD-4.1", "SD-1.6", "SD-3.7", "SD-4.3", "SD-1.11", "SD-1.9"):
        assert f"({rule})" in text.split("check the 6 finding types by hand")[1].split("### 7.")[0]
    assert "Cite the rule ID of each finding" in text
