from __future__ import annotations

import io
import json
import re
from pathlib import Path

import pytest

from devkit_lints import ste_check, ste_rules

FIXTURES = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "ste"
LINE_FORMAT = re.compile(r"^.+\.md:\d+: SD-\d+\.\d+ [a-z-]+ .+$")
LONG_STEP = "1. " + " ".join(["word"] * 22) + "."
LONG_PARAGRAPH = " ".join(["word"] * 22) + "."


def _run(args: list[str], capsys: pytest.CaptureFixture[str]) -> tuple[int, list[str]]:
    code = ste_check.main(args)
    return code, capsys.readouterr().out.splitlines()


def _kinds(text: str, profile: str = "design-proposal", **kwargs: object) -> list[str]:
    return [f.kind for f in ste_check.scan(text, profile, **kwargs)]  # type: ignore[arg-type]


@pytest.mark.req("HR-04")
def test_faults_fixture_reports_each_of_the_six_types_on_its_line(capsys: pytest.CaptureFixture[str]) -> None:
    code, lines = _run([str(FIXTURES / "faults.md"), "--profile", "design-proposal", "--vocab", "1"], capsys)

    assert code == 1
    assert all(LINE_FORMAT.match(line) for line in lines)
    found = {(int(line.split(":")[1]), line.split()[2]) for line in lines}
    assert found == {
        (3, "sentence-length"),
        (5, "do-not-use"),
        (7, "modal-verb"),
        (9, "contraction"),
        (11, "latin-abbreviation"),
        (13, "undefined-abbreviation"),
    }


@pytest.mark.req("HR-04")
def test_rule_ids_follow_the_standard(capsys: pytest.CaptureFixture[str]) -> None:
    _, lines = _run([str(FIXTURES / "faults.md"), "--profile", "adr", "--vocab", "1"], capsys)

    rules = {line.split()[1]: line.split()[2] for line in lines}
    assert rules == {
        "SD-4.1": "sentence-length",
        "SD-1.6": "do-not-use",
        "SD-3.7": "modal-verb",
        "SD-4.3": "contraction",
        "SD-1.11": "latin-abbreviation",
        "SD-1.9": "undefined-abbreviation",
    }


@pytest.mark.req("HR-04")
def test_clean_fixture_exits_zero_with_no_output(capsys: pytest.CaptureFixture[str]) -> None:
    code, lines = _run([str(FIXTURES / "clean.md"), "--profile", "design-proposal"], capsys)

    assert (code, lines) == (0, [])


@pytest.mark.req("HR-04")
def test_numbered_step_limit_is_twenty_but_a_paragraph_keeps_the_profile_limit() -> None:
    assert _kinds(LONG_STEP) == ["sentence-length"]
    assert _kinds(LONG_PARAGRAPH) == []
    assert _kinds(LONG_PARAGRAPH, "runbook") == ["sentence-length"]


@pytest.mark.req("HR-04")
def test_glossary_defines_an_abbreviation(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    doc = tmp_path / "doc.md"
    doc.write_text("The SME approves the draft.\n", encoding="utf-8")
    glossary = tmp_path / "glossary.md"
    glossary.write_text("| SME | A subject-matter expert. |\n", encoding="utf-8")

    without, _ = _run([str(doc), "--profile", "adr"], capsys)
    with_glossary, _ = _run([str(doc), "--profile", "adr", "--glossary", str(glossary)], capsys)

    assert (without, with_glossary) == (1, 0)


@pytest.mark.req("HR-04")
def test_abbreviation_is_defined_by_parentheses_and_flagged_once() -> None:
    assert _kinds("A subject-matter expert (SME) reads it. The SME signs it.") == []
    assert _kinds("The SME reads it. The SME signs it.") == ["undefined-abbreviation"]
    assert _kinds("The API and the URL use JSON.") == []


@pytest.mark.req("HR-04")
def test_fourteen_profiles_each_have_a_word_limit() -> None:
    assert len(ste_rules.PROFILES) == 14
    assert {ste_rules.PROFILES[name] for name in ste_rules.PROFILES} == {20, 25}


@pytest.mark.req("HR-04")
def test_do_not_use_word_comes_from_the_selected_vocabulary_only() -> None:
    vocab = ste_rules.load_vocabulary((1,))

    assert vocab["config"] == "configuration"
    assert _kinds("Edit the config.", vocab=vocab) == ["do-not-use"]
    assert _kinds("Edit the config.") == []
    assert _kinds("Edit the configuration.", vocab=vocab) == []


@pytest.mark.req("HR-04")
def test_conditional_do_not_use_entries_are_skipped() -> None:
    vocab = ste_rules.load_vocabulary((1,))

    assert "settings" not in vocab
    assert "platform" not in vocab


@pytest.mark.req("HR-05")
@pytest.mark.parametrize(
    "args",
    [
        ["--profile", "adr", "--vocab", "1,2,3,4"],
        ["--profile", "adr", "--vocab", "9"],
        ["--profile", "adr", "--vocab", "one"],
        ["--profile", "no-such-profile"],
        ["--profile", "adr", "--glossary", "missing-glossary.md"],
    ],
)
def test_bad_arguments_exit_two(args: list[str], capsys: pytest.CaptureFixture[str]) -> None:
    code, _ = _run([str(FIXTURES / "clean.md"), *args], capsys)

    assert code == 2


@pytest.mark.req("HR-05")
def test_missing_file_exits_two(capsys: pytest.CaptureFixture[str]) -> None:
    code, _ = _run([str(FIXTURES / "absent.md"), "--profile", "adr"], capsys)

    assert code == 2


@pytest.mark.req("HR-05")
def test_one_to_three_vocabularies_are_accepted(capsys: pytest.CaptureFixture[str]) -> None:
    code, _ = _run([str(FIXTURES / "clean.md"), "--profile", "adr", "--vocab", "1,2,8"], capsys)

    assert code == 0


@pytest.mark.req("HR-06")
def test_front_matter_code_inline_code_and_tables_are_skipped() -> None:
    text = (
        "---\ntitle: it should e.g. fail, don't\n---\n\n"
        "```\nThe SME should not, e.g. fail.\n```\n\n"
        "| should | e.g. |\n|---|---|\n| don't | SME |\n\n"
        "Run `should e.g. SME don't` now.\n"
    )

    assert _kinds(text) == []


@pytest.mark.req("HR-06")
def test_headings_are_skipped_and_prose_after_them_is_read() -> None:
    assert _kinds("# It should work\n\nThe client should retry.") == ["modal-verb"]


@pytest.mark.req("HR-06")
def test_findings_carry_the_first_line_of_the_paragraph() -> None:
    findings = ste_check.scan("Intro line.\n\nThe client\nshould retry.", "adr")

    assert [(f.line, f.kind) for f in findings] == [(3, "modal-verb")]


@pytest.mark.req("HR-06")
@pytest.mark.parametrize(
    ("text", "kind"),
    [
        ("The call may fail.", "modal-verb"),
        ("The call needs to fail. Use need to here.", "modal-verb"),
        ("It's a call.", "contraction"),
        ("We can't call.", "contraction"),
        ("Use a list, i.e. a table.", "latin-abbreviation"),
        ("Add more items, etc.", "latin-abbreviation"),
        ("Compare A vs. B.", "latin-abbreviation"),
        ("Use a call (cf. the guide).", "latin-abbreviation"),
    ],
)
def test_each_pattern_is_detected(text: str, kind: str) -> None:
    assert kind in _kinds(text)


SOURCE_LINE = re.compile(r"^.+\.(py|ts):\d+: SD-\d+\.\d+ [a-z-]+ .+$")


@pytest.mark.req("HR-15")
def test_python_source_file_uses_the_source_checker_with_its_default_profile(
    capsys: pytest.CaptureFixture[str],
) -> None:
    code, lines = _run([str(FIXTURES / "faults.py")], capsys)

    assert code == 1
    assert lines
    assert all(SOURCE_LINE.match(line) for line in lines)


@pytest.mark.req("HR-15")
def test_typescript_source_file_is_checked(capsys: pytest.CaptureFixture[str]) -> None:
    code, lines = _run([str(FIXTURES / "faults.ts")], capsys)

    assert code == 1
    assert all(SOURCE_LINE.match(line) for line in lines)


@pytest.mark.req("HR-15")
def test_clean_source_file_exits_zero(capsys: pytest.CaptureFixture[str]) -> None:
    code, lines = _run([str(FIXTURES / "clean.py")], capsys)

    assert (code, lines) == (0, [])


@pytest.mark.req("HR-15")
def test_unsupported_suffix_exits_two_with_a_message(capsys: pytest.CaptureFixture[str]) -> None:
    code = ste_check.main([str(FIXTURES / "unknown.xyz")])

    assert code == 2
    assert "suffix" in capsys.readouterr().err


@pytest.mark.req("HR-15")
def test_markdown_profile_is_optional(capsys: pytest.CaptureFixture[str]) -> None:
    code, lines = _run([str(FIXTURES / "clean.md")], capsys)

    assert (code, lines) == (0, [])


@pytest.mark.req("HR-15")
def test_commit_message_file_reports_findings_with_the_commit_rule(capsys: pytest.CaptureFixture[str]) -> None:
    code, lines = _run(["--commit-msg", str(FIXTURES / "commit-faults.txt")], capsys)

    assert code == 1
    assert any("SD-10.7" in line for line in lines)


@pytest.mark.req("HR-15")
def test_clean_commit_message_exits_zero(capsys: pytest.CaptureFixture[str]) -> None:
    code, lines = _run(["--commit-msg", str(FIXTURES / "commit-clean.txt")], capsys)

    assert (code, lines) == (0, [])


@pytest.mark.req("HR-15")
def test_commit_message_is_read_from_stdin(capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    text = (FIXTURES / "commit-faults.txt").read_text(encoding="utf-8")
    monkeypatch.setattr("sys.stdin", io.StringIO(text))

    code, lines = _run(["--commit-msg", "-"], capsys)

    assert code == 1
    assert lines


@pytest.mark.req("HR-15")
def test_file_and_commit_msg_together_exit_two(capsys: pytest.CaptureFixture[str]) -> None:
    assert ste_check.main([str(FIXTURES / "clean.md"), "--commit-msg", "-"]) == 2
    assert ste_check.main([]) == 2


@pytest.mark.req("HR-15")
def test_json_format_prints_a_list_of_objects_with_stable_keys(capsys: pytest.CaptureFixture[str]) -> None:
    code = ste_check.main([str(FIXTURES / "faults.py"), "--format", "json"])
    data = json.loads(capsys.readouterr().out)

    assert code == 1
    assert data
    assert all(set(item) == {"path", "line", "rule", "kind", "detail"} for item in data)


@pytest.mark.req("HR-15")
def test_json_format_of_a_clean_file_is_an_empty_list(capsys: pytest.CaptureFixture[str]) -> None:
    code = ste_check.main([str(FIXTURES / "clean.py"), "--format", "json"])

    assert (code, json.loads(capsys.readouterr().out)) == (0, [])


@pytest.mark.req("HR-15")
def test_python_syntax_error_exits_two(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    broken = tmp_path / "broken.py"
    broken.write_text("def (:\n")

    assert ste_check.main([str(broken)]) == 2
    assert "cannot parse Python" in capsys.readouterr().err


@pytest.mark.req("HR-15")
def test_a_dash_reads_markdown_text_from_stdin(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO("Whoops, the upload didn't work.\n"))

    code, lines = _run(["-", "--profile", "error-message"], capsys)

    assert code == 1
    assert lines
    assert all(line.startswith("-:") for line in lines)


@pytest.mark.req("HR-15")
def test_clean_text_from_stdin_exits_zero(capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO("The file did not upload. Upload a smaller file.\n"))

    assert _run(["-", "--profile", "error-message"], capsys) == (0, [])
