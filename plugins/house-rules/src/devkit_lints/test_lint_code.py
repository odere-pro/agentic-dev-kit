from __future__ import annotations

from pathlib import Path

import pytest

from devkit_lints import lint_code

pytestmark = pytest.mark.req("SH-STYLE")
ROOT = Path(__file__).resolve().parents[4]
SUMMARY_ONE_COMMENT = "lint-code: 1 comments, 0 docstrings (0 docstring lines)"
DOCSTRINGS = (
    '"""Module text."""\n'
    "\n"
    "LIMIT = 3\n"
    '"""Attribute text."""\n'
    "\n"
    "\n"
    "class Box:\n"
    '    """Class text\n'
    "\n"
    '    on 3 lines."""\n'
    "\n"
    "    def size(self) -> int:\n"
    "        '''Method text.'''\n"
    "        return LIMIT\n"
    "\n"
    "\n"
    "async def run() -> None:\n"
    '    """Function text."""\n'
)


def test_real_repo_has_no_comments() -> None:
    assert lint_code.main(["--root", str(ROOT)]) == 0


def test_comment_is_found_but_directives_and_strings_are_not(tmp_path: Path) -> None:
    f = tmp_path / "a.py"
    f.write_text(
        "#!/usr/bin/env python3\n"
        "x = 1  # explain x\n"
        "y = 2  # noqa: E501\n"
        "z = '# not a comment'\n"
        "w = 3  # lint-tests: ok measured budget\n"
    )
    assert [line for line, _ in lint_code.comments(f)] == [2]
    assert lint_code.main(["--root", str(tmp_path)]) == 1


def test_licence_and_encoding_lines_are_allowed(tmp_path: Path) -> None:
    f = tmp_path / "b.py"
    f.write_text(
        "# -*- coding: utf-8 -*-\n# SPDX-License-Identifier: MIT\n# Copyright 2026 The Authors\nx = 1  # why x is 1\n"
    )
    assert [line for line, _ in lint_code.comments(f)] == [4]


@pytest.mark.req("HR-26")
def test_each_docstring_is_a_finding_with_its_line_count(tmp_path: Path) -> None:
    f = tmp_path / "a.py"
    f.write_text(DOCSTRINGS)
    assert lint_code.docstrings(f) == [(1, 1), (4, 1), (8, 3), (13, 1), (18, 1)]


@pytest.mark.req("HR-26")
def test_strings_that_are_values_are_not_docstrings(tmp_path: Path) -> None:
    f = tmp_path / "a.py"
    f.write_text('NAME = """text"""\nprint("text")\nx = f"{NAME}"\n')
    assert lint_code.docstrings(f) == []


@pytest.mark.req("HR-26")
def test_the_summary_counts_docstrings_and_their_lines_apart_from_comments(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "a.py").write_text(DOCSTRINGS + "x = 1  # explain x\n")
    assert lint_code.main(["--root", str(tmp_path)]) == 1
    out = capsys.readouterr().out.splitlines()
    assert "a.py:8: docstring in code; move the text to the folder AGENTS.md, an ADR or TODO.md" in out
    assert out[-1] == "lint-code: 1 comments, 5 docstrings (7 docstring lines)"


@pytest.mark.req("HR-26")
def test_a_file_with_only_directives_passes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "a.py").write_text("#!/usr/bin/env python3\n# SPDX-License-Identifier: MIT\nx = 1  # noqa: E501\n")
    assert lint_code.main(["--root", str(tmp_path)]) == 0
    assert capsys.readouterr().out.splitlines()[-1] == "lint-code: 0 comments, 0 docstrings (0 docstring lines)"


@pytest.mark.req("HR-26")
def test_a_file_that_does_not_parse_exits_two(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "a.py").write_text("def broken(:\n")
    assert lint_code.main(["--root", str(tmp_path)]) == 2
    assert "a.py" in capsys.readouterr().err


@pytest.mark.req("HR-SIZE")
@pytest.mark.parametrize(("value", "code"), [('"allow"', 0), ('"ban"', 1)])
def test_code_comments_setting_allows_or_bans_comments(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], value: str, code: int
) -> None:
    (tmp_path / "devkit.toml").write_text(f"[lints]\ncode_comments = {value}\n")
    (tmp_path / "a.py").write_text('"""Text."""\nx = 1  # explain x\n' if code == 0 else "x = 1  # explain x\n")
    assert lint_code.main(["--root", str(tmp_path)]) == code
    assert capsys.readouterr().out.splitlines()[-1] == (
        "lint-code: comments allowed" if code == 0 else SUMMARY_ONE_COMMENT
    )


@pytest.mark.req("HR-SIZE")
def test_an_unknown_code_comments_value_exits_two(tmp_path: Path) -> None:
    (tmp_path / "devkit.toml").write_text('[lints]\ncode_comments = "some"\n')
    assert lint_code.main(["--root", str(tmp_path)]) == 2
