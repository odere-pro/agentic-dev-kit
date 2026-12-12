"""Commit lint: header shape, types, scope, subject words, trailers, PII and identity. pii-scan: synthetic"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from devkit_lints.commit_lint import Settings, lint_message, main

pytestmark = pytest.mark.req("HR-COMMIT")

EMAIL = "a.person" + "@example.se"
DEFAULT = Settings()


def codes(text: str, settings: Settings = DEFAULT) -> list[str]:
    return [p.code for p in lint_message(text, settings)]


def test_a_good_message_has_no_problems() -> None:
    assert codes("feat(lints): add a commit lint\n\n- one item\n") == []


def test_a_header_without_a_type_is_a_bad_header() -> None:
    assert codes("add a commit lint") == ["bad-header"]


def test_an_unknown_type_is_named() -> None:
    assert codes("feature: add a lint") == ["bad-type"]
    assert codes("feature: add a lint", Settings(types=("feature",))) == []


def test_scope_required_needs_a_scope() -> None:
    assert codes("feat: add a lint", Settings(scope_required=True)) == ["no-scope"]
    assert codes("feat(x): add a lint", Settings(scope_required=True)) == []


def test_a_breaking_change_mark_is_a_good_header() -> None:
    assert codes("feat(api)!: drop the old route") == []


def test_a_subject_over_the_word_limit_is_too_long() -> None:
    assert codes("fix: " + " ".join(["word"] * 9), Settings(subject_words=8)) == ["subject-words"]
    assert codes("fix: " + " ".join(["word"] * 9), Settings(subject_words=0)) == []


def test_line_two_must_be_blank() -> None:
    assert codes("fix: a thing\nmore text") == ["no-blank-line"]


@pytest.mark.parametrize(
    ("forbid", "found"),
    [((), []), (("Co-Authored-By",), ["trailer"]), (("*",), ["trailer", "trailer"]), (("signed-off-by",), ["trailer"])],
)
def test_forbidden_trailers_are_named_case_free(forbid: tuple[str, ...], found: list[str]) -> None:
    text = "fix: a thing\n\nbody\n\nCo-authored-by: Bot <bot>\nSigned-off-by: A <a>\n"
    assert codes(text, Settings(forbid_trailers=forbid)) == found


def test_pii_in_a_message_is_named_by_kind_and_never_by_value(tmp_path: Path) -> None:
    problems = lint_message(f"fix: mail {EMAIL}\n\nsee /Users/someone/x", Settings(root=tmp_path))
    assert [(p.code, p.detail) for p in problems] == [
        ("pii", "email in the message"),
        ("pii", "home path in the message"),
    ]
    assert all(EMAIL not in p.detail for p in problems)


def test_a_revert_message_from_git_is_accepted() -> None:
    assert codes('Revert "feat(x): add a lint"\n\nThis reverts commit abc.\n') == []


def _git(root: Path, *args: str, email: str = "dev@example.invalid") -> None:
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull, "HOME": str(root)}
    env |= {"GIT_AUTHOR_NAME": "Dev", "GIT_AUTHOR_EMAIL": email, "GIT_COMMITTER_NAME": "Dev"}
    env |= {"GIT_COMMITTER_EMAIL": email}
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, env=env)


def _repo(tmp_path: Path, toml: str) -> Path:
    (tmp_path / "devkit.toml").write_text(toml, encoding="utf-8")
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "commit", "-q", "--allow-empty", "-m", "chore: start")
    _git(tmp_path, "commit", "-q", "--allow-empty", "-m", "fix: a thing")
    _git(tmp_path, "commit", "-q", "--allow-empty", "-m", "Fixed things", email="other@example.invalid")
    return tmp_path


def test_a_range_names_each_bad_commit_and_its_identity(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = _repo(tmp_path, '[commit]\nidentity_email = "dev@example.invalid"\n')
    assert main(["--range", "HEAD~2..HEAD", "--root", str(root)]) == 1
    lines = capsys.readouterr().out.splitlines()
    assert [ln.split(": ", 2)[1] for ln in lines[:-1]] == ["identity", "bad-header"]
    assert lines[-1] == "commit-lint: 2 problems in 2 commits"


def test_a_clean_message_file_exits_zero(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "msg.txt").write_text("docs: say what the lint does\n", encoding="utf-8")
    assert main(["--file", str(tmp_path / "msg.txt"), "--root", str(tmp_path)]) == 0
    assert capsys.readouterr().out == "commit-lint: 0 problems in 1 commits\n"


def test_a_wrong_setting_type_exits_two(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "devkit.toml").write_text('[commit]\nscope_required = "yes"\n', encoding="utf-8")
    (tmp_path / "msg.txt").write_text("docs: x\n", encoding="utf-8")
    assert main(["--file", str(tmp_path / "msg.txt"), "--root", str(tmp_path)]) == 2
    assert "scope_required must be a true or false" in capsys.readouterr().err


def test_a_bad_range_exits_two(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = _repo(tmp_path, "")
    assert main(["--range", "nope..HEAD", "--root", str(root)]) == 2
    assert capsys.readouterr().err.startswith("commit-lint: git log failed")
