from __future__ import annotations

from pathlib import Path

import pytest

from devkit_regcheck.__main__ import main
from devkit_regcheck.drift import line_hash

APP = "app"
CITE = "demo_gate/use.py:1"
TEXT = "A person confirms each finding before it leaves the tool."


def _answer(root: Path, *extra: str, rule: str = "GDPR-08", cite: str = CITE, text: str = TEXT) -> int:
    return main(["answer", "--root", str(root), "--app", APP, "--rule", rule, "--cite", cite, "--text", text, *extra])


def _file(root: Path) -> Path:
    return root / APP / "docs/reg-review.md"


def _statuses(root: Path, capsys: pytest.CaptureFixture[str], reg: str = "gdpr") -> str:
    main(["--root", str(root), "--reg", reg, "--app", APP])
    return capsys.readouterr().out


@pytest.mark.req("R5-S3")
def test_an_answer_writes_the_row_with_the_pinned_line(repo: Path) -> None:
    assert _answer(repo) == 0
    digest = line_hash((repo / CITE.split(":")[0]).read_text().splitlines()[0])
    assert f"| GDPR-08 | {TEXT} {CITE}#{digest} | |" in _file(repo).read_text().splitlines()


@pytest.mark.req("R5-S3")
def test_an_answered_rule_shows_answered_in_the_check_and_fresh_in_drift(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert "REVIEW   GDPR-08" in _statuses(repo, capsys)
    assert _answer(repo) == 0
    capsys.readouterr()
    assert "ANSWERED GDPR-08" in _statuses(repo, capsys)
    assert main(["drift", "--root", str(repo), "--app", APP]) == 0
    assert "FRESH GDPR-08" in capsys.readouterr().out


@pytest.mark.req("R5-S3")
def test_the_answer_turns_stale_when_the_cited_line_changes(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _answer(repo)
    capsys.readouterr()
    target = repo / CITE.split(":")[0]
    target.write_text("changed = 1\n" + "".join(target.read_text().splitlines(keepends=True)[1:]))
    assert main(["drift", "--root", str(repo), "--app", APP]) == 1
    assert "STALE GDPR-08" in capsys.readouterr().out


@pytest.mark.req("R5-S3")
def test_a_second_answer_replaces_the_row_and_keeps_the_others(repo: Path) -> None:
    _answer(repo)
    _answer(repo, rule="GDPR-09", text="A DPIA is named as a release gate in the spec.")
    _answer(repo, text="A person confirms every finding in the review screen.")
    rows = [ln for ln in _file(repo).read_text().splitlines() if ln.startswith("| GDPR")]
    assert [r.split("|")[1].strip() for r in rows] == ["GDPR-08", "GDPR-09"]
    assert "every finding in the review screen" in rows[0]


@pytest.mark.req("R5-S3")
def test_the_sign_off_cell_is_always_empty(repo: Path) -> None:
    _file(repo).parent.mkdir(parents=True)
    _file(repo).write_text(
        "| Rule | Answer | Sign-off |\n|---|---|---|\n"
        "| GDPR-08 | old answer, long enough to count | A. Person 2026-01-01 |\n"
    )
    _answer(repo)
    row = next(ln for ln in _file(repo).read_text().splitlines() if ln.startswith("| GDPR-08"))
    assert row.endswith("| |")


@pytest.mark.req("R5-S3")
def test_a_warn_capable_rule_takes_an_answer(repo: Path) -> None:
    assert _answer(repo, rule="AIA-06") == 0


@pytest.mark.req("R5-S3")
@pytest.mark.parametrize(
    ("kwargs", "reason"),
    [
        ({"rule": "NOPE-01"}, "NOPE-01"),
        ({"rule": "GDPR-01"}, "GDPR-01"),
        ({"cite": "demo_gate/gone.py:1"}, "file is gone"),
        ({"cite": "demo_gate/use.py:9999"}, "line is gone"),
        ({"cite": "../outside.py:1"}, "../outside.py:1"),
        ({"cite": "no-line"}, "no-line"),
        ({"text": "too short"}, "20"),
        ({"text": "A long answer | with a bar in the text"}, "|"),
    ],
)
def test_bad_input_exits_2_names_the_reason_and_writes_nothing(
    repo: Path, capsys: pytest.CaptureFixture[str], kwargs: dict[str, str], reason: str
) -> None:
    assert _answer(repo, **kwargs) == 2
    assert reason in capsys.readouterr().out
    assert not _file(repo).exists()


@pytest.mark.req("R5-S3")
def test_an_unknown_app_exits_2(repo: Path) -> None:
    code = main(["answer", "--root", str(repo), "--app", "nope", "--rule", "GDPR-08", "--cite", CITE, "--text", TEXT])
    assert code == 2


@pytest.mark.req("R5-S3")
def test_an_empty_answers_path_exits_2_with_the_key_name(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    toml = repo / "devkit.toml"
    toml.write_text(toml.read_text().replace("[regcheck]\n", '[regcheck]\nanswers = ""\n'))
    assert _answer(repo) == 2
    assert "answers" in capsys.readouterr().out


SEPARATORS = ["\n", "\r", "\r\n", "\x0b", "\x0c", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029"]


@pytest.mark.req("R5-S3")
@pytest.mark.parametrize("sep", SEPARATORS, ids=["+".join(f"U+{ord(c):04X}" for c in s) for s in SEPARATORS])
def test_a_text_with_any_line_separator_exits_2_and_writes_nothing(
    repo: Path, capsys: pytest.CaptureFixture[str], sep: str
) -> None:
    assert _answer(repo, text=f"A person confirms each finding{sep}a stray line that stays") == 2
    assert "line break" in capsys.readouterr().out
    assert not _file(repo).exists()


@pytest.mark.req("R5-S3")
@pytest.mark.parametrize("sep", SEPARATORS, ids=["+".join(f"U+{ord(c):04X}" for c in s) for s in SEPARATORS])
def test_a_cite_with_any_line_separator_exits_2_and_writes_nothing(
    repo: Path, capsys: pytest.CaptureFixture[str], sep: str
) -> None:
    assert _answer(repo, cite=f"{CITE}{sep}") == 2
    assert "cite" in capsys.readouterr().out
    assert not _file(repo).exists()


@pytest.mark.req("R5-S3")
@pytest.mark.parametrize("char", ["\x00", "\x07", "\x1b", "\t", "\x7f", "\x9b"])
def test_a_text_with_a_control_character_exits_2_and_names_it(
    repo: Path, capsys: pytest.CaptureFixture[str], char: str
) -> None:
    assert _answer(repo, text=f"A person confirms each{char}finding in the tool") == 2
    assert f"U+{ord(char):04X}" in capsys.readouterr().out
    assert not _file(repo).exists()
