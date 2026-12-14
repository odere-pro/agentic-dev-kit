from __future__ import annotations

import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path

from devkit_lints.eval_scaffolds import SCRIPT_KEY

PLUGINS = Path(__file__).resolve().parents[3]
SNAPSHOT = Path(__file__).with_name("eval_scaffold_trees.json")
SOURCES = ("fixture", "fixture/base", "fixture/change", "../../tests/fixtures/demo")
SKIP = {".git", "__pycache__"}
PACKAGE_PREFIX = "devkit_"
TIMEOUT_S = 60


class ScaffoldError(RuntimeError):
    pass


def case_id(case: Path) -> str:
    return f"{case.parent.parent.name}/{case.name}"


def script_of(case: Path) -> Path:
    found = SCRIPT_KEY.search((case / "case.yaml").read_text(encoding="utf-8"))
    if found is None:
        raise ScaffoldError(f"{case_id(case)}: case.yaml has no scaffold_script")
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
        ["python3", "-I", str(script)],
        cwd=work,
        env=env,
        capture_output=True,
        text=True,
        timeout=TIMEOUT_S,
        check=False,
    )


def digest(data: bytes) -> str:
    return hashlib.sha256(data.replace(str(PLUGINS).encode(), b"<plugins>")).hexdigest()[:16]


def _entry(case: Path, rel: str, path: Path) -> str:
    if path.is_symlink():
        return "link:" + Path(os.readlink(path)).relative_to(PLUGINS).as_posix()
    data = path.read_bytes()
    mode = "+x" if path.stat().st_mode & 0o111 else ""
    copied = any((case / src / rel).is_file() and (case / src / rel).read_bytes() == data for src in SOURCES)
    return ("fixture" if copied else digest(data)) + mode


def _same_tree(copy: Path, source: Path) -> bool:
    files = [f for f in copy.rglob("*") if f.is_file() and "__pycache__" not in f.parts]
    return bool(files) and all(
        (source / f.relative_to(copy)).is_file() and (source / f.relative_to(copy)).read_bytes() == f.read_bytes()
        for f in files
    )


def package_copy(work: Path, path: Path) -> str | None:
    if path.parent != work or path.is_symlink() or not path.name.startswith(PACKAGE_PREFIX):
        return None
    sources = sorted(PLUGINS.glob(f"*/src/{path.name}"))
    return f"copy:{path.name}" if any(_same_tree(path, s) for s in sources) else None


def files_of(case: Path, work: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for top, dirs, names in os.walk(work):
        copies = {d: package_copy(work, Path(top) / d) for d in dirs}
        out.update({(Path(top) / d).relative_to(work).as_posix(): c for d, c in copies.items() if c})
        dirs[:] = [d for d in dirs if d not in SKIP and not copies[d]]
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
        "log": digest(_git(work, "log", "--format=%an %ae%n%B").encode()),
        "config": digest(_git(work, "config", "--local", "--get-regexp", r"^(user|commit)\.").encode()),
        "status": _git(work, "status", "--porcelain"),
    }


def tree_of(case: Path, script: Path, base: Path) -> dict[str, object]:
    home, work = base / "home", base / "work"
    home.mkdir()
    work.mkdir()
    done = run_scaffold(script, home, work)
    if done.returncode != 0:
        raise ScaffoldError(f"{case_id(case)}: the scaffold failed: {done.stderr.strip()}")
    return {"files": files_of(case, work), "git": git_of(work)}


def record(case: Path, snapshot: Path = SNAPSHOT) -> bool:
    held = json.loads(snapshot.read_text(encoding="utf-8"))
    if case_id(case) in held:
        return False
    with tempfile.TemporaryDirectory() as base:
        held[case_id(case)] = tree_of(case, script_of(case), Path(base))
    snapshot.write_text(json.dumps(held, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return True
