from __future__ import annotations

from pathlib import Path

import pytest

from devkit_regcheck.__main__ import main
from devkit_regcheck.core import Finding
from devkit_regcheck.drift import Drift
from devkit_regcheck.review import Report, build_report

APP = "app"
FAIL = Finding("GDPR-03", "FAIL", "no consent", "src/a.py:3", "high", "why", "add the consent call")
WARN = Finding("GDPR-09", "WARN", "weak log", "src/b.py:9", "medium", "why", "fix", "Who reads the log?")
REVIEW = Finding("GDPR-07", "REVIEW", "Who confirms?")
PASS = Finding("GDPR-01", "PASS", "title")
STALE = Drift("GDPR-07", "STALE", "src/a.py:3", "line changed")


def _report(
    *found: Finding, drift: tuple[Drift, ...] = (), missing: tuple[str, ...] = (), strict: bool = False
) -> Report:
    return build_report(APP, list(found), list(drift), list(missing), strict)


def _main(root: Path, *extra: str) -> int:
    return main(["review", "--root", str(root), "--app", APP, *extra])


@pytest.mark.req("R5-S2")
def test_a_clean_run_has_the_report_shape_and_exits_0() -> None:
    report = _report(PASS, PASS)
    assert report.lines == [
        "compliance-review on app",
        "fail: none",
        "warn: none",
        "review open: 0    stale: 0",
        "not declared but applies: none",
        "no violations found by these 2 checks",
    ]
    assert report.code == 0


@pytest.mark.req("R5-S2")
def test_a_fail_gives_one_line_with_rule_place_and_fix_and_exit_1() -> None:
    report = _report(PASS, FAIL)
    assert "fail: GDPR-03, src/a.py:3, add the consent call" in report.lines
    assert report.lines[-1] == "violations found: 1"
    assert report.code == 1


@pytest.mark.req("R5-S2")
def test_a_warn_gives_one_line_with_the_human_question_and_keeps_exit_0() -> None:
    report = _report(PASS, WARN)
    assert "warn: GDPR-09, Who reads the log?" in report.lines
    assert "fail: none" in report.lines
    assert report.code == 0


@pytest.mark.req("R5-S2")
def test_an_open_review_row_counts_and_only_strict_makes_it_exit_1() -> None:
    assert _report(PASS, REVIEW).code == 0
    strict = _report(PASS, REVIEW, strict=True)
    assert "review open: 1    stale: 0" in strict.lines
    assert strict.code == 1


@pytest.mark.req("R5-S2")
def test_a_stale_answer_exits_1_and_counts() -> None:
    report = _report(PASS, drift=(STALE,))
    assert "review open: 0    stale: 1" in report.lines
    assert report.code == 1


@pytest.mark.req("R5-S2")
def test_missing_documents_are_listed() -> None:
    report = _report(PASS, missing=("ai-act", "nis2"))
    assert "not declared but applies: ai-act, nis2" in report.lines


@pytest.mark.req("R5-S2")
def test_an_error_status_exits_2_and_the_result_is_not_valid() -> None:
    report = _report(PASS, Finding("GDPR-06", "ERROR", "loader not importable"))
    assert report.code == 2
    assert report.lines[-1] == "1 checks could not run; the result is not valid"
    assert "error: GDPR-06, loader not importable" in report.lines


@pytest.mark.req("R5-S2")
def test_the_report_never_says_compliant() -> None:
    for report in (_report(PASS), _report(PASS, FAIL), _report(PASS, WARN, REVIEW)):
        assert "compliant" not in "\n".join(report.lines)


@pytest.mark.req("R5-S2")
def test_review_on_the_demo_app_exits_0(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _main(repo) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "compliance-review on app"
    assert lines[1:3] == ["fail: none", "warn: none"]
    assert lines[-1].startswith("no violations found by these ")


@pytest.mark.req("R5-S2")
def test_review_exits_1_on_a_stale_answer(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    answers = repo / APP / "docs/reg-review.md"
    answers.parent.mkdir(parents=True)
    answers.write_text("| GDPR-07 | A person confirms each finding, see gone.py:3 | |\n")
    assert _main(repo) == 1
    assert "stale: 1" in capsys.readouterr().out


@pytest.mark.req("R5-S2")
def test_review_strict_exits_1_while_a_review_rule_is_open(repo: Path) -> None:
    assert _main(repo, "--strict") == 1


@pytest.mark.req("R5-S2")
def test_review_names_a_document_that_applies_and_is_not_declared(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = repo / APP / "spec/regulations.yaml"
    path.write_text("".join(ln for ln in path.read_text().splitlines(keepends=True) if "owasp-llm" not in ln))
    _main(repo)
    out = capsys.readouterr().out
    assert any(ln.startswith("not declared but applies:") and "owasp-llm" in ln for ln in out.splitlines())


@pytest.mark.req("R5-S2")
def test_review_exits_2_for_an_unknown_app(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["review", "--root", str(repo), "--app", "nope"]) == 2
    assert "nope" in capsys.readouterr().out


@pytest.mark.req("R5-S2")
def test_review_exits_2_on_an_invalid_profile(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (repo / APP / "spec/regulation-profile.yaml").write_text("fields: {shoe_size: 1}\n")
    assert _main(repo) == 2
    assert "shoe_size" in capsys.readouterr().out


@pytest.mark.req("R5-S2")
def test_a_stale_answer_alone_names_the_stale_answers_in_the_last_line() -> None:
    report = _report(PASS, drift=(STALE,))
    assert report.code == 1
    assert report.lines[-1] == "not passed: stale answers: 1"


@pytest.mark.req("R5-S2")
def test_an_open_review_under_strict_names_the_open_rows_in_the_last_line() -> None:
    report = _report(PASS, REVIEW, strict=True)
    assert report.code == 1
    assert report.lines[-1] == "not passed: open review rows under --strict: 1"


@pytest.mark.req("R5-S2")
def test_a_fail_and_a_stale_answer_name_both_reasons() -> None:
    report = _report(PASS, FAIL, drift=(STALE,))
    assert report.lines[-1] == "violations found: 1; stale answers: 1"


@pytest.mark.req("R5-S2")
@pytest.mark.parametrize(
    ("found", "drift", "strict"),
    [((PASS,), (), False), ((PASS, FAIL), (), False), ((PASS,), (STALE,), False), ((PASS, REVIEW), (), True)],
)
def test_the_no_violations_line_shows_only_with_exit_0(
    found: tuple[Finding, ...], drift: tuple[Drift, ...], strict: bool
) -> None:
    report = _report(*found, drift=drift, strict=strict)
    assert report.lines[-1].startswith("no violations found by these ") == (report.code == 0)
