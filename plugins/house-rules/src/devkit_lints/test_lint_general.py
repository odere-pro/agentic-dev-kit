"""The general lint fails on case-study words in plugins/ and docs/ and skips out/ and docs/delivery/."""

from __future__ import annotations

from pathlib import Path

import pytest

from devkit_lints import lint_general

pytestmark = pytest.mark.req("LINT-GENERAL")

APP = "referral" + "-check"
RADAR = "ticket" + "-radar"
REQ = "R-M" + "3"
TREQ = "T-M" + "12"


def _write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


OTHER_WORDS = ["ref" + "check", "case" + "shared", "c" + "gm", "Ac" + "me", "re" + "hearsal"]


@pytest.mark.parametrize("word", [APP, RADAR, *OTHER_WORDS])
def test_each_banned_word_is_found_in_plugins(tmp_path: Path, word: str) -> None:
    _write(tmp_path, "plugins/x/README.md", f"A line with {word} in it.\n")
    assert lint_general.scan(tmp_path) == [("plugins/x/README.md", 1, word.lower())]


def test_requirement_ids_are_found_in_docs(tmp_path: Path) -> None:
    _write(tmp_path, "docs/note.md", f"See {REQ} and {TREQ}.\n")
    found = lint_general.scan(tmp_path)
    assert [(f[1], f[2]) for f in found] == [(1, REQ), (1, TREQ)]


def test_out_and_delivery_folders_are_skipped(tmp_path: Path) -> None:
    _write(tmp_path, "docs/delivery/a.md", f"{APP}\n")
    _write(tmp_path, "plugins/p/out/a.md", f"{APP}\n")
    _write(tmp_path, "other/a.md", f"{APP}\n")
    assert lint_general.scan(tmp_path) == []


def test_clean_text_and_embedded_letters_pass(tmp_path: Path) -> None:
    _write(tmp_path, "plugins/x/a.md", "The pgmx tool and the ACMEx text. R-M is not an id.\n")
    assert lint_general.scan(tmp_path) == []


def test_main_returns_one_and_prints_place_without_listing_other_files(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _write(tmp_path, "plugins/x/a.py", f"x = '{APP}'\n")
    assert lint_general.main(["--root", str(tmp_path)]) == 1
    out = capsys.readouterr().out
    assert "plugins/x/a.py:1:" in out and "lint-general: 1 hits" in out


def test_main_returns_zero_on_a_clean_tree(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _write(tmp_path, "plugins/x/a.md", "Clean.\n")
    assert lint_general.main(["--root", str(tmp_path)]) == 0
    assert "lint-general: 0 hits" in capsys.readouterr().out


def test_binary_files_are_ignored(tmp_path: Path) -> None:
    path = tmp_path / "plugins/x/blob.bin"
    path.parent.mkdir(parents=True)
    path.write_bytes(b"\xff\xfe" + APP.encode())
    assert lint_general.scan(tmp_path) == []
