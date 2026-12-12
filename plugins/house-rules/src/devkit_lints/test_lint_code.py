from __future__ import annotations

from pathlib import Path

import pytest

from devkit_lints import lint_code

pytestmark = pytest.mark.req("SH-STYLE")
ROOT = Path(__file__).resolve().parents[4]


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


@pytest.mark.req("HR-SIZE")
@pytest.mark.parametrize(("value", "code"), [('"allow"', 0), ('"ban"', 1)])
def test_code_comments_setting_allows_or_bans_comments(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], value: str, code: int
) -> None:
    (tmp_path / "devkit.toml").write_text(f"[lints]\ncode_comments = {value}\n")
    (tmp_path / "a.py").write_text("x = 1  # explain x\n")
    assert lint_code.main(["--root", str(tmp_path)]) == code
    assert capsys.readouterr().out.splitlines()[-1] == (
        "lint-code: comments allowed" if code == 0 else "lint-code: 1 comments"
    )


@pytest.mark.req("HR-SIZE")
def test_an_unknown_code_comments_value_exits_two(tmp_path: Path) -> None:
    (tmp_path / "devkit.toml").write_text('[lints]\ncode_comments = "some"\n')
    assert lint_code.main(["--root", str(tmp_path)]) == 2
