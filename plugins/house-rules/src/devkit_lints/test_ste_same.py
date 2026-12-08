from __future__ import annotations

from pathlib import Path

import pytest

from devkit_lints import ste_check, ste_same

PY_OLD = '"""Module doc."""\n\n# You should add.\ndef f(a):\n    """It may add."""\n    return a + 1  # It\'s one.\n'
PY_NEW = (
    '"""Module text."""\n\n# Add one.\n# The value grows.\ndef f(a):\n    """Add one."""\n    return a + 1  # One.\n'
)
PY_CODE = PY_NEW.replace("a + 1", "a + 2")
TS_OLD = "// You should add.\nconst a = 1; // It's one.\n/*\n * Old.\n */\nconst b = 2;\n"
TS_NEW = "// Add one.\nconst a = 1; // One.\n/* New. */\nconst b = 2;\n"


def _write(folder: Path, name: str, text: str) -> str:
    path = folder / name
    path.write_text(text, encoding="utf-8")
    return str(path)


@pytest.mark.req("HR-15")
@pytest.mark.parametrize(
    ("old", "new", "suffix", "same"),
    [
        (PY_OLD, PY_NEW, "py", True),
        (PY_OLD, PY_CODE, "py", False),
        (TS_OLD, TS_NEW, "ts", True),
        (TS_OLD, TS_NEW.replace("= 2", "= 3"), "ts", False),
    ],
)
def test_same_code_compares_code_without_comments(old: str, new: str, suffix: str, same: bool) -> None:
    assert ste_same.same_code(old, new, suffix) is same


@pytest.mark.req("HR-15")
def test_python_string_that_is_not_a_docstring_counts_as_code() -> None:
    old = 'X = "You should read."\n'

    assert ste_same.same_code(old, 'X = "Read."\n', "py") is False


@pytest.mark.req("HR-15")
def test_same_code_cli_exits_zero_for_comment_changes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    old = _write(tmp_path, "old.txt", PY_OLD)
    new = _write(tmp_path, "new.py", PY_NEW)

    assert ste_check.main(["--same-code", old, new]) == 0
    assert "same code" in capsys.readouterr().out


@pytest.mark.req("HR-15")
def test_same_code_cli_exits_one_for_code_changes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    old = _write(tmp_path, "old.py", PY_OLD)
    new = _write(tmp_path, "new.py", PY_CODE)

    assert ste_check.main(["--same-code", old, new]) == 1
    assert "code changed" in capsys.readouterr().out


@pytest.mark.req("HR-15")
def test_same_code_cli_rejects_markdown_and_a_second_input(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    old = _write(tmp_path, "old.md", "Text.\n")
    new = _write(tmp_path, "new.md", "Text.\n")

    assert ste_check.main(["--same-code", old, new]) == 2
    assert ste_check.main(["--same-code", old, new, "--commit-msg", "-"]) == 2
    assert "suffix" in capsys.readouterr().err
