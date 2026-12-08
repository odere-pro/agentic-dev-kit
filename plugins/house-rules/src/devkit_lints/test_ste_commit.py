from __future__ import annotations

from pathlib import Path

import pytest

from devkit_lints import ste_commit

FIXTURES = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "ste"
SCISSORS = "# ------------------------ >8 ------------------------"


def _kinds(text: str) -> list[str]:
    return [f.kind for f in ste_commit.check_message(text)]


@pytest.mark.req("HR-14")
def test_clean_fixture_has_no_findings() -> None:
    assert ste_commit.check_message((FIXTURES / "commit-clean.txt").read_text()) == []


@pytest.mark.req("HR-14")
def test_faults_fixture_reports_each_fault_on_its_line() -> None:
    found = {(f.line, f.kind) for f in ste_commit.check_message((FIXTURES / "commit-faults.txt").read_text())}

    assert found == {
        (1, "subject-length"),
        (1, "subject-mood"),
        (1, "subject-full-stop"),
        (2, "body-separator"),
        (2, "modal-verb"),
    }


@pytest.mark.req("HR-14")
def test_findings_carry_the_commit_rule() -> None:
    findings = ste_commit.check_message("Added x.\n")

    assert {f.rule for f in findings} == {"SD-10.7"}


@pytest.mark.req("HR-14")
@pytest.mark.parametrize(
    "subject",
    [
        "add x",
        "feat(a)!: remove y",
        "Embed the lib",
        "Bring it back",
        "Pass the flag",
        "fix: address the status",
        "Proceed to feed seed",
        "fix: focus the view",
        "feat(eval-kit): datasets and evals over model chains",
        "Wring out the cache",
    ],
)
def test_imperative_subjects_pass_the_mood_check(subject: str) -> None:
    assert "subject-mood" not in _kinds(subject)


@pytest.mark.req("HR-14")
@pytest.mark.parametrize("subject", ["Added x", "fix(core): fixes y", "feat: adding z", "Adds x"])
def test_non_imperative_subjects_fail_the_mood_check(subject: str) -> None:
    assert "subject-mood" in _kinds(subject)


@pytest.mark.req("HR-14")
def test_subject_of_72_characters_passes_and_73_fails() -> None:
    assert "subject-length" not in _kinds("a" * 72)
    assert "subject-length" in _kinds("a" * 73)


@pytest.mark.req("HR-14")
def test_comment_lines_and_text_after_scissors_are_ignored() -> None:
    text = f"add x\n\n# Added things should\n{SCISSORS}\ndiff --git a b\nThey shouldn't pass.\n"

    assert _kinds(text) == []


@pytest.mark.req("HR-14")
def test_trailers_are_skipped_but_other_last_paragraph_is_checked() -> None:
    clean = "add x\n\nBody text.\n\nSigned-off-by: A Dev <a@b.c>\nCo-authored-by: B <b@c.d>\n"
    dirty = "add x\n\nBody text.\n\nYou should stop. Reviewed-by: A\n"

    assert _kinds(clean) == []
    assert _kinds(dirty) == ["modal-verb"]


@pytest.mark.req("HR-14")
def test_body_line_numbers_match_the_message() -> None:
    findings = ste_commit.check_message("add x\n\nFine line.\n\nIt shouldn't work.\n")

    assert [f.line for f in findings] == [5]


@pytest.mark.req("HR-14")
def test_parse_log_splits_commits_on_the_nul_marker() -> None:
    raw = "\x00abcdef1234567890\nadd x\n\nBody.\n\x001234567abcdef\nfix y\n"

    assert ste_commit.parse_log(raw) == [("abcdef1", "add x\n\nBody.\n"), ("1234567", "fix y\n")]


@pytest.mark.req("HR-14")
def test_format_range_lines_use_sha_line_rule_kind_detail() -> None:
    lines = ste_commit.format_findings([("abcdef1", "Added x.\n")])

    assert all(line.startswith("abcdef1:1: SD-10.7 subject-") for line in lines)
    assert len(lines) == 2


@pytest.mark.req("HR-14")
def test_main_reports_a_range_through_the_log_reader(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(ste_commit, "read_log", lambda rng: "\x00abcdef1234\nAdded x\n")

    code = ste_commit.main(["--range", "a..b"])

    assert code == 1
    assert capsys.readouterr().out.startswith("abcdef1:1: SD-10.7 subject-mood")


@pytest.mark.req("HR-14")
def test_main_returns_zero_for_a_clean_range(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ste_commit, "read_log", lambda rng: "\x00abcdef1234\nadd x\n")

    assert ste_commit.main(["--range", "a..b"]) == 0
