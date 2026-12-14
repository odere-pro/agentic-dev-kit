from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from devkit_lints.eval_scaffolds import SCRIPT_KEY
from devkit_lints.eval_snapshot import PLUGINS, SNAPSHOT, case_id, files_of, record, script_of, tree_of

pytestmark = pytest.mark.req("HR-31")
COMMIT_MESSAGE = "commit-faults.txt"


def scaffold_cases() -> list[Path]:
    found = (p.parent for p in sorted(PLUGINS.glob("*/evals/*/case.yaml")))
    return [case for case in found if SCRIPT_KEY.search((case / "case.yaml").read_text(encoding="utf-8"))]


CASES = scaffold_cases()


def test_every_case_with_a_scaffold_has_a_snapshot() -> None:
    expected = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    assert sorted(case_id(c) for c in CASES) == sorted(expected)


@pytest.mark.parametrize("case", CASES, ids=case_id)
def test_the_scaffold_builds_the_recorded_workspace(case: Path, tmp_path: Path) -> None:
    expected = json.loads(SNAPSHOT.read_text(encoding="utf-8"))[case_id(case)]
    assert tree_of(case, script_of(case), tmp_path) == expected


def fixture_names(case: Path) -> set[str]:
    root = case / "fixture"
    names = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    return {n.removeprefix("base/").removeprefix("change/") for n in names if n != COMMIT_MESSAGE}


@pytest.mark.parametrize("case", [c for c in CASES if (c / "fixture").is_dir()], ids=case_id)
def test_the_recorded_workspace_holds_every_fixture_file(case: Path) -> None:
    files = json.loads(SNAPSHOT.read_text(encoding="utf-8"))[case_id(case)]["files"]
    assert isinstance(files, dict)
    assert fixture_names(case) <= set(files)


def test_record_adds_a_new_case_once_and_keeps_the_others(tmp_path: Path) -> None:
    case = CASES[0]
    snapshot = tmp_path / "trees.json"
    held = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    rest = {k: v for k, v in held.items() if k != case_id(case)}
    snapshot.write_text(json.dumps(rest), encoding="utf-8")
    assert record(case, snapshot) is True
    assert json.loads(snapshot.read_text(encoding="utf-8")) == held
    assert record(case, snapshot) is False


def test_a_copied_plugin_package_is_one_entry_and_a_local_package_is_walked(tmp_path: Path) -> None:
    for name in ("devkit_context", "devkit_local"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "src" / "devkit_context").mkdir(parents=True)
    (tmp_path / "src" / "devkit_context" / "one.py").write_text("", encoding="utf-8")
    shutil.copy(PLUGINS / "house-rules/src/devkit_context/__init__.py", tmp_path / "devkit_context/__init__.py")
    files = files_of(CASES[0], tmp_path)
    assert files["devkit_context"] == "copy:devkit_context"
    assert "devkit_context/__init__.py" not in files
    assert "devkit_local/__init__.py" in files
    assert "src/devkit_context/one.py" in files


def test_a_changed_copy_of_a_plugin_package_is_walked_file_by_file(tmp_path: Path) -> None:
    (tmp_path / "devkit_context").mkdir()
    (tmp_path / "devkit_context" / "__init__.py").write_text("CHANGED = 1\n", encoding="utf-8")
    files = files_of(CASES[0], tmp_path)
    assert "devkit_context" not in files
    assert files["devkit_context/__init__.py"] != "fixture"
