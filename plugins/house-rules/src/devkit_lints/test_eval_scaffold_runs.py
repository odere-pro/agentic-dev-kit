from __future__ import annotations

import hashlib
import json
import os
import subprocess
from pathlib import Path

import pytest

from devkit_lints.eval_scaffolds import SCRIPT_KEY

pytestmark = pytest.mark.req("HR-31")
PLUGINS = Path(__file__).resolve().parents[3]
SNAPSHOT = Path(__file__).with_name("eval_scaffold_trees.json")
SOURCES = ("fixture", "fixture/base", "fixture/change", "../../tests/fixtures/demo")
SKIP = {".git", "__pycache__"}
COMMIT_MESSAGE = "commit-faults.txt"


def scaffold_cases() -> list[Path]:
    found = (p.parent for p in sorted(PLUGINS.glob("*/evals/*/case.yaml")))
    return [case for case in found if SCRIPT_KEY.search((case / "case.yaml").read_text(encoding="utf-8"))]


def case_id(case: Path) -> str:
    return f"{case.parent.parent.name}/{case.name}"


def script_of(case: Path) -> Path:
    found = SCRIPT_KEY.search((case / "case.yaml").read_text(encoding="utf-8"))
    assert found is not None
    return case / found.group(1)


def run_scaffold(script: Path, home: Path, work: Path) -> subprocess.CompletedProcess[str]:
    env = {
        "PATH": os.environ["PATH"],
        "HOME": str(home),
        "TMPDIR": str(home),
        "TERM": "dumb",
        "GIT_CONFIG_NOSYSTEM": "1",
    }
    return subprocess.run(
        ["bash", str(script)], cwd=work, env=env, capture_output=True, text=True, timeout=60, check=False
    )


def _digest(data: bytes) -> str:
    return hashlib.sha256(data.replace(str(PLUGINS).encode(), b"<plugins>")).hexdigest()[:16]


def _entry(case: Path, rel: str, path: Path) -> str:
    if path.is_symlink():
        return "link:" + Path(os.readlink(path)).relative_to(PLUGINS).as_posix()
    data = path.read_bytes()
    mode = "+x" if path.stat().st_mode & 0o111 else ""
    copied = any((case / src / rel).is_file() and (case / src / rel).read_bytes() == data for src in SOURCES)
    return ("fixture" if copied else _digest(data)) + mode


def files_of(case: Path, work: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for top, dirs, names in os.walk(work):
        dirs[:] = [d for d in dirs if d not in SKIP]
        for name in [*names, *(d for d in dirs if (Path(top) / d).is_symlink())]:
            path = Path(top) / name
            rel = path.relative_to(work).as_posix()
            out[rel] = _entry(case, rel, path)
    return dict(sorted(out.items()))


def _git(work: Path, *args: str) -> str:
    done = subprocess.run(["git", "-C", str(work), *args], capture_output=True, text=True, check=False)
    return done.stdout.strip()


def git_of(work: Path) -> dict[str, str] | None:
    if not (work / ".git").is_dir():
        return None
    return {
        "head": _git(work, "symbolic-ref", "HEAD"),
        "refs": _git(work, "for-each-ref", "--format=%(refname)"),
        "log": _digest(_git(work, "log", "--format=%an %ae%n%B").encode()),
        "config": _digest(_git(work, "config", "--local", "--get-regexp", r"^(user|commit)\.").encode()),
        "status": _git(work, "status", "--porcelain"),
    }


def tree_of(case: Path, script: Path, tmp_path: Path) -> dict[str, object]:
    home, work = tmp_path / "home", tmp_path / "work"
    home.mkdir()
    work.mkdir()
    done = run_scaffold(script, home, work)
    assert done.returncode == 0, done.stderr
    return {"files": files_of(case, work), "git": git_of(work)}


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
def test_the_workspace_holds_every_fixture_file(case: Path, tmp_path: Path) -> None:
    files = tree_of(case, script_of(case), tmp_path)["files"]
    assert isinstance(files, dict)
    assert fixture_names(case) <= set(files)
