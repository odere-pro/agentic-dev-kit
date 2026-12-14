from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from devkit_lints import lint_structure, structure_tables

FIXTURES = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "structure"
NEW_KEYS = ("tests_named", "marker", "code", "file_table", "feature_map", "imports", "public", "banned", "only_at")


def copy(tmp_path: Path, name: str) -> Path:
    return Path(shutil.copytree(FIXTURES / name, tmp_path / name))


def run(root: Path) -> list[str]:
    return [str(p) for p in lint_structure.lint(root, lint_structure.load(root))]


def codes(root: Path, *wanted: str) -> list[str]:
    return [line for line in run(root) if any(f" {code} " in line for code in wanted)]


def set_config(root: Path, **values: str) -> None:
    path = root / "devkit.toml"
    lines = [line for line in path.read_text().splitlines() if line.split(" = ")[0] not in values]
    path.write_text("\n".join([*lines, *(f"{k} = {v}" for k, v in values.items())]) + "\n")


@pytest.mark.req("FF-02")
def test_the_good_tree_passes_each_check(capsys: pytest.CaptureFixture[str]) -> None:
    assert lint_structure.main(["--root", str(FIXTURES / "good")]) == 0
    assert capsys.readouterr().out.splitlines() == ["lint-structure: 0 problems in 2 feature folders"]


@pytest.mark.req("FF-02")
def test_a_file_table_finds_a_file_without_a_row_and_a_row_without_a_file() -> None:
    assert codes(FIXTURES / "bad", "FS-08") == [
        "src/alpha/AGENTS.md: FS-08 one.py has no row in the file table",
        "src/alpha/AGENTS.md: FS-08 the file table names gone.py, which does not exist",
    ]


@pytest.mark.req("FF-02")
def test_a_file_table_row_takes_several_names_and_a_glob(tmp_path: Path) -> None:
    root = copy(tmp_path, "good")
    folder = root / "src" / "alpha"
    (folder / "extra.py").write_text("X = 1\n")
    (folder / "more.py").write_text("Y = 1\n")
    path = folder / "AGENTS.md"
    path.write_text(path.read_text().replace("| `one.py` |", "| `one.py`, `extra.py`, `mo*.py` |"))
    assert codes(root, "FS-08") == []


@pytest.mark.req("FF-02")
def test_a_folder_doc_without_a_file_table_gives_one_finding(tmp_path: Path) -> None:
    root = copy(tmp_path, "good")
    path = root / "src" / "alpha" / "AGENTS.md"
    path.write_text(path.read_text().replace("| File | What it holds |", "| Name | What |"))
    assert codes(root, "FS-08") == ["src/alpha/AGENTS.md: FS-08 no table | File | What it holds | in ## How"]


@pytest.mark.req("FF-03")
def test_the_feature_map_finds_a_folder_without_a_row_and_a_row_without_a_folder() -> None:
    assert codes(FIXTURES / "bad", "FS-09") == [
        "src/AGENTS.md: FS-09 the feature delta has no row in the feature map",
        "src/AGENTS.md: FS-09 the feature map names gamma, which is not a feature folder",
    ]


@pytest.mark.req("FF-03")
def test_feature_map_gives_each_row_and_its_imports() -> None:
    text = (FIXTURES / "bad" / "src" / "AGENTS.md").read_text()
    assert structure_tables.feature_map(text) == {"alpha": {"beta"}, "beta": {"alpha"}, "gamma": set()}
    assert structure_tables.feature_map("# No table\n") == {}


@pytest.mark.req("FF-03")
def test_map_problems_lists_the_folders_itself_without_a_feature_list() -> None:
    assert structure_tables.map_problems(FIXTURES / "bad" / "src") == [
        "the feature delta has no row in the feature map",
        "the feature map names gamma, which is not a feature folder",
    ]


@pytest.mark.req("FF-01")
def test_with_a_marker_only_a_folder_with_the_marker_is_a_feature(tmp_path: Path) -> None:
    root = copy(tmp_path, "good")
    assert lint_structure.feature_folders(root, lint_structure.load(root)) == [root / "src/alpha", root / "src/beta"]
    set_config(root, marker='""')
    assert "src/notes/AGENTS.md: FS-01 missing" in run(root)


@pytest.mark.req("FF-07")
def test_a_python_file_in_a_tests_folder_must_be_a_test_file() -> None:
    assert codes(FIXTURES / "bad", "FS-13") == [
        "src/beta: FS-13 tests/helpers.py is in a tests folder but is not a test file"
    ]


@pytest.mark.req("FF-07")
def test_the_tests_folder_check_needs_tests_folder(tmp_path: Path) -> None:
    root = copy(tmp_path, "bad")
    set_config(root, tests='"beside"')
    assert codes(root, "FS-13") == []


@pytest.mark.req("FF-08")
def test_a_banned_path_and_a_folder_outside_only_at_are_found() -> None:
    assert codes(FIXTURES / "bad", "FS-14") == [
        "build: FS-14 a banned path",
        "src/alpha/docs: FS-14 a folder docs that may sit only at docs",
    ]


@pytest.mark.req("FF-08")
def test_banned_and_only_at_must_stay_in_the_repo(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = copy(tmp_path, "good")
    set_config(root, banned='["../x"]')
    assert lint_structure.main(["--root", str(root)]) == 2
    assert "paths must stay in the repo: ../x" in capsys.readouterr().err


@pytest.mark.req("FF-11")
def test_a_folder_without_python_gets_the_table_map_and_banned_checks_only(tmp_path: Path) -> None:
    root = copy(tmp_path, "bad")
    set_config(root, marker='"AGENTS.md"', code='[".md", ".txt"]')
    for path in (root / "src").rglob("*.py"):
        path.unlink()
    (root / "src" / "beta" / "tests" / "data.json").write_text("{}\n")
    (root / "src" / "beta" / "rules.txt").write_text("rule\n")
    found = run(root)
    assert "src/beta/AGENTS.md: FS-08 rules.txt has no row in the file table" in found
    assert {line.split(" ")[1] for line in found} == {"FS-07", "FS-08", "FS-09", "FS-11", "FS-14"}


@pytest.mark.req("FF-11")
def test_code_must_hold_file_suffixes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = copy(tmp_path, "good")
    set_config(root, code='["py"]')
    assert lint_structure.main(["--root", str(root)]) == 2
    assert "[structure] code" in capsys.readouterr().err


@pytest.mark.req("FF-11")
@pytest.mark.parametrize(("key", "value"), [("marker", '"a/b"'), ("only_at", "{ docs = 3 }"), ("public", '"yes"')])
def test_a_bad_new_key_exits_two_and_names_the_key(
    tmp_path: Path, key: str, value: str, capsys: pytest.CaptureFixture[str]
) -> None:
    root = copy(tmp_path, "good")
    set_config(root, **{key: value})
    assert lint_structure.main(["--root", str(root)]) == 2
    assert f"[structure] {key}" in capsys.readouterr().err


@pytest.mark.req("FF-11")
def test_a_project_without_the_new_keys_gets_the_old_findings_only(tmp_path: Path) -> None:
    root = copy(tmp_path, "bad")
    path = root / "devkit.toml"
    path.write_text("\n".join(x for x in path.read_text().splitlines() if x.split(" = ")[0] not in NEW_KEYS) + "\n")
    assert run(root) == []


@pytest.mark.req("FF-07")
def test_a_skipped_folder_in_a_tests_folder_is_not_read(tmp_path: Path) -> None:
    root = copy(tmp_path, "good")
    (root / "src" / "beta" / "tests" / "fixtures").mkdir()
    (root / "src" / "beta" / "tests" / "fixtures" / "data.py").write_text("X = 1\n")
    assert codes(root, "FS-13") == [
        "src/beta: FS-13 tests/fixtures/data.py is in a tests folder but is not a test file"
    ]
    (root / "devkit.toml").write_text((root / "devkit.toml").read_text() + '\n[lints]\nskip = ["fixtures"]\n')
    assert codes(root, "FS-13") == []


@pytest.mark.req("FF-08")
def test_a_banned_path_in_the_skip_set_is_found_but_not_its_contents(tmp_path: Path) -> None:
    root = copy(tmp_path, "good")
    set_config(root, banned='["out", "**/*.log"]')
    (root / "out").mkdir()
    (root / "out" / "a.txt").write_text("a\n")
    (root / "out" / "run.log").write_text("x\n")
    (root / "run.log").write_text("x\n")
    assert codes(root, "FS-14") == ["out: FS-14 a banned path", "run.log: FS-14 a banned path"]


@pytest.mark.req("FF-07")
def test_the_tests_folder_check_has_its_own_switch(tmp_path: Path) -> None:
    root = copy(tmp_path, "bad")
    set_config(root, tests_named="false")
    assert codes(root, "FS-13") == []
    path = root / "devkit.toml"
    path.write_text('[structure]\nroots = ["src"]\ntests = "folder"\nfile_table = false\nmarker = "__init__.py"\n')
    assert codes(root, "FS-13") == []


@pytest.mark.req("FF-03")
def test_a_duplicate_row_in_the_feature_map_is_found(tmp_path: Path) -> None:
    root = copy(tmp_path, "good")
    path = root / "src" / "AGENTS.md"
    path.write_text(path.read_text() + "| `beta` | Doubles the value again. | none |\n")
    assert codes(root, "FS-09", "FS-10") == ["src/AGENTS.md: FS-09 the feature map has 2 rows for beta"]
