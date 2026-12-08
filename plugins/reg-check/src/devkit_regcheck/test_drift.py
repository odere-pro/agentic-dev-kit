"""RC-15: `drift` marks an answer STALE when its cited file or line is gone or its line hash changed."""

from __future__ import annotations

from pathlib import Path

import pytest

from devkit_regcheck.__main__ import main
from devkit_regcheck.drift import line_hash

APP = "app"
CODE = "app/src/gate.py"
ANSWER_TEXT = "A person confirms each finding before it leaves the tool, see"


def _write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _answers(root: Path, *cites: str) -> None:
    rows = "".join(f"| GDPR-0{i} | {ANSWER_TEXT} {c} | ok |\n" for i, c in enumerate(cites, 1))
    _write(root, "app/docs/reg-review.md", "| Rule | Answer | By |\n|---|---|---|\n" + rows)


def _drift(root: Path, capsys: pytest.CaptureFixture[str]) -> tuple[int, str]:
    code = main(["drift", "--root", str(root), "--app", APP])
    return code, capsys.readouterr().out


@pytest.mark.req("RC-15")
def test_an_answer_with_a_live_citation_is_fresh(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _write(repo, CODE, "one\ntwo\nthree\n")
    _answers(repo, f"{CODE}:2")
    code, out = _drift(repo, capsys)
    assert code == 0
    assert "FRESH" in out
    assert "STALE" not in out


@pytest.mark.req("RC-15")
def test_a_missing_file_makes_the_answer_stale(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _answers(repo, f"{CODE}:2")
    code, out = _drift(repo, capsys)
    assert code == 1
    assert f"STALE GDPR-01 {CODE}:2" in out
    assert "file is gone" in out


@pytest.mark.req("RC-15")
def test_a_line_past_the_end_makes_the_answer_stale(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _write(repo, CODE, "one\ntwo\n")
    _answers(repo, f"{CODE}:9")
    code, out = _drift(repo, capsys)
    assert code == 1
    assert "line is gone" in out


@pytest.mark.req("RC-15")
def test_a_changed_line_hash_makes_the_answer_stale(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _write(repo, CODE, "one\ntwo\nthree\n")
    _answers(repo, f"{CODE}:2#{line_hash('two')}")
    assert _drift(repo, capsys)[0] == 0
    _write(repo, CODE, "one\nTWO changed\nthree\n")
    code, out = _drift(repo, capsys)
    assert code == 1
    assert "line changed" in out


@pytest.mark.req("RC-15")
def test_an_answer_without_a_citation_is_listed_and_does_not_fail(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _answers(repo, "by the design review")
    code, out = _drift(repo, capsys)
    assert code == 0
    assert "UNCITED GDPR-01" in out


@pytest.mark.req("RC-15")
def test_the_last_line_counts_the_stale_answers(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _write(repo, CODE, "one\n")
    _answers(repo, f"{CODE}:1", f"{CODE}:5")
    code, out = _drift(repo, capsys)
    assert code == 1
    assert out.strip().splitlines()[-1] == "drift: 1 fresh, 1 stale, 0 uncited."


@pytest.mark.req("RC-15")
def test_a_missing_answers_file_is_not_an_error(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, out = _drift(repo, capsys)
    assert code == 0
    assert "drift: 0 fresh, 0 stale, 0 uncited." in out


@pytest.mark.req("RC-15")
def test_an_unknown_app_exits_two(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code = main(["drift", "--root", str(repo), "--app", "nope"])
    assert code == 2
    assert "unknown app" in capsys.readouterr().out
