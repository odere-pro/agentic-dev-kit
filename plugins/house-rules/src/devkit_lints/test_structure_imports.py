from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from devkit_lints import lint_structure, structure_imports

FIXTURES = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "structure"
ALL = {"alpha": {"beta", "delta"}, "beta": {"alpha", "delta"}, "delta": set()}


def copy(tmp_path: Path, name: str) -> Path:
    return Path(shutil.copytree(FIXTURES / name, tmp_path / name))


def codes(root: Path, *wanted: str) -> list[str]:
    found = lint_structure.lint(root, lint_structure.load(root))
    return [str(p) for p in found if p.code in wanted]


def write(root: Path, rel: str, text: str) -> None:
    (root / rel).write_text(text)


@pytest.mark.req("FF-04")
def test_an_import_that_the_map_row_does_not_name_is_found() -> None:
    assert codes(FIXTURES / "bad", "FS-10") == [
        "src/beta/two.py:1: FS-10 imports delta, which the feature map row of beta does not name"
    ]


@pytest.mark.req("FF-04")
@pytest.mark.parametrize(
    "line",
    ["from alpha import VALUE\n", "import alpha.one as other\n", "from alpha import one\n", "import os, alpha\n"],
)
def test_each_import_form_of_a_feature_is_read(tmp_path: Path, line: str) -> None:
    root = copy(tmp_path, "good")
    write(root, "src/alpha/__init__.py", "")
    write(root, "src/beta/__init__.py", "")
    write(root, "src/alpha/one.py", f"{line.replace('alpha', 'beta')}\nVALUE = 2\n")
    assert [p.split(": ", 1)[1] for p in codes(root, "FS-10")] == [
        "FS-10 imports beta, which the feature map row of alpha does not name"
    ]


@pytest.mark.req("FF-04")
def test_the_import_check_reads_the_code_and_does_not_run_it(tmp_path: Path) -> None:
    root = copy(tmp_path, "good")
    marker = tmp_path / "ran"
    write(root, "src/alpha/one.py", f"from pathlib import Path\n\nPath({str(marker)!r}).write_text('x')\nVALUE = 2\n")
    assert codes(root, "FS-10", "FS-12") == []
    assert not marker.exists()


@pytest.mark.req("FF-04")
def test_imports_of_the_own_feature_and_of_other_packages_are_good(tmp_path: Path) -> None:
    root = copy(tmp_path, "good")
    write(root, "src/alpha/one.py", "import json\nfrom . import two\nfrom alpha.two import X\n\nVALUE = 2\n")
    write(root, "src/alpha/two.py", "import json\n\nX = json.dumps(1)\n")
    assert codes(root, "FS-10", "FS-12") == []


@pytest.mark.req("FF-04")
def test_a_feature_without_a_map_row_may_import_no_feature(tmp_path: Path) -> None:
    root = FIXTURES / "bad" / "src"
    found = structure_imports.import_problems(root, {}, ["beta", "delta"])
    assert found == [("src/beta/two.py:1", "FS-10", "imports delta, which the feature map row of beta does not name")]


@pytest.mark.req("FF-05")
def test_a_cycle_in_the_imports_column_names_its_features() -> None:
    assert codes(FIXTURES / "bad", "FS-11") == ["src/AGENTS.md: FS-11 a cycle in the feature map: alpha, beta"]


@pytest.mark.req("FF-05")
def test_cycles_gives_each_cycle_once_and_a_self_import() -> None:
    declared = {"a": {"b"}, "b": {"c"}, "c": {"a"}, "d": {"d"}, "e": {"a"}, "f": {"gone"}}
    assert structure_imports.cycles(declared) == [["a", "b", "c"], ["d"]]
    assert structure_imports.cycles({"a": {"b"}, "b": set()}) == []


@pytest.mark.req("FF-06")
def test_an_import_of_a_submodule_of_a_different_feature_is_found() -> None:
    assert codes(FIXTURES / "bad", "FS-12") == [
        "src/alpha/one.py:1: FS-12 imports beta.two, a submodule of beta; import the package beta"
    ]


@pytest.mark.req("FF-06")
@pytest.mark.parametrize(
    ("line", "found"),
    [
        ("from alpha import VALUE\n", []),
        ("import alpha\n", []),
        (
            "from alpha import one\n",
            ["src/beta/two.py:1: FS-12 imports alpha.one, a submodule of alpha; import the package alpha"],
        ),
        (
            "import alpha.one\n",
            ["src/beta/two.py:1: FS-12 imports alpha.one, a submodule of alpha; import the package alpha"],
        ),
    ],
)
def test_the_public_surface_is_the_feature_package(tmp_path: Path, line: str, found: list[str]) -> None:
    root = copy(tmp_path, "good")
    write(root, "src/beta/two.py", f"{line}\nDOUBLE = 4\n")
    assert codes(root, "FS-10", "FS-12") == found


@pytest.mark.req("FF-06")
def test_a_root_inside_a_package_strips_the_package_prefix(tmp_path: Path) -> None:
    root = copy(tmp_path, "good")
    (root / "app").mkdir()
    shutil.move(root / "src", root / "app" / "src")
    write(root, "app/__init__.py", "")
    write(root, "app/src/__init__.py", "")
    write(root, "devkit.toml", (root / "devkit.toml").read_text().replace('roots = ["src"]', 'roots = ["app/src"]'))
    write(root, "app/src/alpha/one.py", "from app.src.beta import two\nfrom ..beta.two import DOUBLE\n\nVALUE = 2\n")
    assert [p.split(" ", 2)[:2] for p in codes(root, "FS-10", "FS-12")] == [
        ["app/src/alpha/one.py:1:", "FS-10"],
        ["app/src/alpha/one.py:2:", "FS-10"],
    ]


@pytest.mark.req("FF-06")
def test_public_alone_checks_the_surface_without_the_map(tmp_path: Path) -> None:
    root = copy(tmp_path, "bad")
    path = root / "devkit.toml"
    path.write_text(path.read_text().replace("imports = true", "imports = false"))
    assert [p.split(" ")[1] for p in codes(root, "FS-10", "FS-11", "FS-12")] == ["FS-12"]


@pytest.mark.req("FF-06")
def test_a_name_that_the_package_exports_is_not_a_submodule_import(tmp_path: Path) -> None:
    root = copy(tmp_path, "good")
    write(root, "src/alpha/__init__.py", 'from alpha.one import VALUE, one\n\n__all__ = ["VALUE", "one"]\n')
    write(root, "src/alpha/one.py", "VALUE = 2\n\n\ndef one() -> int:\n    return 1\n")
    write(root, "src/beta/two.py", "from alpha import one\n\nDOUBLE = one() * 2\n")
    assert codes(root, "FS-10", "FS-12") == []


@pytest.mark.req("FF-04")
def test_a_file_that_does_not_parse_gets_a_finding(tmp_path: Path) -> None:
    root = copy(tmp_path, "good")
    write(root, "src/alpha/broken.py", "def (:\n")
    assert codes(root, "FS-10") == [
        "src/alpha/broken.py:1: FS-10 the file does not parse, so its imports are not checked"
    ]
