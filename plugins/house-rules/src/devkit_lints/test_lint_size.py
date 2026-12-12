"""Module size and function complexity stay under the limits that devkit.toml sets."""

from __future__ import annotations

from pathlib import Path

import pytest

from devkit_lints.lint_size import complexity, main

pytestmark = pytest.mark.req("HR-SIZE")

BRANCHY = (
    "def f(x):\n"
    "    if x == 1:\n        return 1\n"
    "    elif x == 2:\n        return 2\n"
    "    for i in range(x):\n        if i:\n            break\n"
    "    while x:\n        x -= 1\n"
    "    try:\n        pass\n    except ValueError:\n        pass\n"
    "    return [y for y in range(3) if y]\n"
)


def _run(root: Path, capsys: pytest.CaptureFixture[str], toml: str = "") -> tuple[int, list[str]]:
    if toml:
        (root / "devkit.toml").write_text(toml, encoding="utf-8")
    code = main(["--root", str(root)])
    return code, capsys.readouterr().out.splitlines()


def test_complexity_counts_each_branch_and_loop() -> None:
    assert complexity("def f():\n    return 1\n") == {"f": 1}
    assert complexity(BRANCHY) == {"f": 7}


def test_ternaries_comprehensions_and_a_wildcard_case_add_nothing() -> None:
    source = (
        "def f(x):\n    match x:\n        case 1:\n"
        "            return [y for y in x if y] if x else 0\n        case _:\n            return 0\n"
    )
    assert complexity(source) == {"f": 2}


def test_a_try_else_adds_one() -> None:
    assert complexity("def f():\n    try:\n        pass\n    except A:\n        pass\n    else:\n        pass\n") == {
        "f": 3
    }


def test_nested_functions_and_methods_are_counted_alone() -> None:
    source = (
        "class A:\n    def m(self, x):\n        def inner():\n"
        "            if x:\n                return 1\n        return inner\n"
    )
    assert complexity(source) == {"A.m": 1, "A.m.inner": 2}


def test_small_code_passes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "a.py").write_text("def f():\n    return 1\n", encoding="utf-8")
    assert _run(tmp_path, capsys) == (0, ["lint-size: 0 problems in 1 modules"])


def test_a_long_module_and_a_complex_function_are_named(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg/long.py").write_text("x = 1\n" * 6, encoding="utf-8")
    (tmp_path / "pkg/branchy.py").write_text(BRANCHY, encoding="utf-8")
    code, lines = _run(tmp_path, capsys, "[lints]\nmax_module_lines = 5\nmax_complexity = 6\n")
    assert code == 1
    assert lines == [
        "pkg/branchy.py:1: SZ-02 function f has complexity 7 (max 6)",
        "pkg/branchy.py: SZ-01 module has 15 lines (max 5)",
        "pkg/long.py: SZ-01 module has 6 lines (max 5)",
        "lint-size: 3 problems in 2 modules",
    ]


def test_test_modules_are_skipped_unless_the_settings_count_them(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    for name in ("test_a.py", "a_test.py", "conftest.py"):
        (tmp_path / name).write_text("x = 1\n" * 4, encoding="utf-8")
    assert _run(tmp_path, capsys, "[lints]\nmax_module_lines = 3\n") == (0, ["lint-size: 0 problems in 0 modules"])
    code, lines = _run(tmp_path, capsys, "[lints]\nmax_module_lines = 3\nsize_tests = true\n")
    assert (code, lines[-1]) == (1, "lint-size: 3 problems in 3 modules")


def test_a_module_that_does_not_parse_is_named(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "bad.py").write_text("def (:\n", encoding="utf-8")
    assert _run(tmp_path, capsys) == (1, ["bad.py: SZ-03 module does not parse", "lint-size: 1 problems in 1 modules"])


def test_a_wrong_setting_type_exits_two(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, _ = _run(tmp_path, capsys, '[lints]\nmax_complexity = "ten"\n')
    assert code == 2
