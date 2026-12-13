from __future__ import annotations

import json
from pathlib import Path

import pytest

from devkit_lints import ste_check, ste_suggest

pytestmark = pytest.mark.req("R5-S6")
ROOT = Path(__file__).resolve().parents[4]
PROPOSAL = ROOT / "plugins/house-rules/tests/fixtures/ste/proposal.md"
EXAMPLE = ROOT / "plugins/house-rules/skills/ste/examples/suggest.md"
PROPOSAL_PATH = "plugins/house-rules/tests/fixtures/ste/proposal.md"


def repeat(word: str, times: int = 3) -> str:
    return " ".join([f"The {word} works."] * times) + "\n"


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("README.md", "readme"),
        ("plugins/x/readme.md", "readme"),
        ("docs/adr/0003-choice.md", "adr"),
        ("docs/runbooks/restore.md", "runbook"),
        ("docs/runbook-restore.md", "runbook"),
        (".git/COMMIT_EDITMSG", "commit-message"),
        (".git/STE_COMMIT_MSG", "commit-message"),
        ("src/app/main.py", "code-comment"),
        ("src/app/view.ts", "code-comment"),
        ("docs/how-to-deploy.md", "how-to-guide"),
        ("docs/incident-2026.md", "incident-report"),
        (".github/pull_request_template.md", "pull-request"),
        ("docs/notes.md", "design-proposal"),
        ("docs/runbooks/README.md", "runbook"),
    ],
)
def test_profile_comes_from_the_path(path: str, expected: str) -> None:
    assert ste_suggest.profile_for(Path(path)) == expected


def test_subject_vocabulary_needs_a_noun_three_times(tmp_path: Path) -> None:
    doc = tmp_path / "README.md"
    doc.write_text(repeat("endpoint", 3) + repeat("pipeline", 2), encoding="utf-8")
    result = ste_suggest.suggest(doc)
    assert (result.profile, result.vocab, result.excluded) == ("readme", (3,), ())


def test_plural_nouns_count_and_code_blocks_do_not(tmp_path: Path) -> None:
    doc = tmp_path / "README.md"
    doc.write_text("Two endpoints and one endpoint and endpoints.\n\n```\npipeline pipeline pipeline\n```\n")
    assert ste_suggest.suggest(doc).vocab == (3,)


def test_always_loaded_vocabulary_is_listed_first_and_not_repeated(tmp_path: Path) -> None:
    doc = tmp_path / "docs/adr/0001-x.md"
    doc.parent.mkdir(parents=True)
    doc.write_text(repeat("service") + repeat("branch"), encoding="utf-8")
    result = ste_suggest.suggest(doc)
    assert (result.profile, result.vocab) == ("adr", (1, 4))


def test_no_profile_row_loads_nothing_without_nouns(tmp_path: Path) -> None:
    doc = tmp_path / "README.md"
    doc.write_text("Plain text.\n", encoding="utf-8")
    assert ste_suggest.suggest(doc).vocab == ()


def test_total_never_passes_three_and_excluded_ones_are_named(tmp_path: Path) -> None:
    doc = tmp_path / "docs/adr/0001-x.md"
    doc.parent.mkdir(parents=True)
    doc.write_text(repeat("endpoint") + repeat("payload") + repeat("branch") + repeat("test"), encoding="utf-8")
    result = ste_suggest.suggest(doc)
    assert result.vocab == (1, 3, 4)
    assert result.excluded == (5,)


def test_more_matching_nouns_win_and_a_tie_goes_to_the_lower_number() -> None:
    result = ste_suggest.suggest(PROPOSAL)
    assert (result.profile, result.vocab, result.excluded) == ("design-proposal", (1, 3, 8), (4, 5))


def test_api_reference_takes_one_subject_vocabulary(tmp_path: Path) -> None:
    doc = tmp_path / "api.md"
    doc.write_text(repeat("branch") + repeat("test"), encoding="utf-8")
    result = ste_suggest.suggest(doc, "api-reference")
    assert (result.vocab, result.excluded) == ((3, 4), (5,))


def test_a_given_profile_overrides_the_path(tmp_path: Path) -> None:
    doc = tmp_path / "README.md"
    doc.write_text("Plain text.\n", encoding="utf-8")
    assert ste_suggest.suggest(doc, "runbook").vocab == (6,)


def test_line_and_json_forms() -> None:
    result = ste_suggest.suggest(PROPOSAL)
    assert result.line() == "--profile design-proposal --vocab 1,3,8"
    assert json.loads(result.as_json()) == {"profile": "design-proposal", "vocab": [1, 3, 8], "excluded": [4, 5]}
    bare = ste_suggest.Suggestion("readme", (), ())
    assert bare.line() == "--profile readme"


def test_cli_prints_one_pasteable_line_and_excluded_on_stderr(capsys: pytest.CaptureFixture[str]) -> None:
    assert ste_check.main(["--suggest", str(PROPOSAL)]) == 0
    captured = capsys.readouterr()
    assert captured.out == "--profile design-proposal --vocab 1,3,8\n"
    assert captured.err == "ste_check: excluded vocabularies 4, 5: over the limit of 3\n"


def test_cli_json_format(capsys: pytest.CaptureFixture[str]) -> None:
    assert ste_check.main(["--suggest", str(PROPOSAL), "--format", "json"]) == 0
    assert json.loads(capsys.readouterr().out)["vocab"] == [1, 3, 8]


def test_cli_suggest_with_a_profile_flag(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    doc = tmp_path / "notes.md"
    doc.write_text("Plain text.\n", encoding="utf-8")
    assert ste_check.main(["--suggest", str(doc), "--profile", "runbook"]) == 0
    assert capsys.readouterr().out == "--profile runbook --vocab 6\n"


def test_cli_suggest_needs_a_readable_file_and_no_other_input(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert ste_check.main(["--suggest", str(tmp_path / "none.md")]) == 2
    assert "none.md" in capsys.readouterr().err
    assert ste_check.main(["--suggest", str(PROPOSAL), str(PROPOSAL)]) == 2


def test_cli_suggest_on_a_binary_file_exits_2_and_names_it(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    blob = tmp_path / "blob.md"
    blob.write_bytes(b"\xff\xfe\x00binary")
    assert ste_check.main(["--suggest", str(blob)]) == 2
    assert capsys.readouterr().err == f"ste_check: {blob}: not a UTF-8 text file\n"


def test_example_equals_the_command_output(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.chdir(ROOT)
    code = ste_check.main(["--suggest", PROPOSAL_PATH])
    output = capsys.readouterr().out.rstrip("\n")
    text = EXAMPLE.read_text(encoding="utf-8")
    assert f"```text\n{output}\n```" in text
    assert f"Exit code: {code}." in text
