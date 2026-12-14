from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

pytestmark = [
    pytest.mark.req("R5-C3"),
    pytest.mark.skipif(shutil.which("make") is None, reason="make not installed"),
]

REPO = Path(__file__).resolve().parents[4]
STUB = """#!/bin/sh
pwd >> "$TYPE_HOOKS_LOG"
ls ./*.py >/dev/null 2>&1 || { echo "There are no .py[i] files in directory '.'"; exit 2; }
exit 0
"""


def tree(tmp_path: Path) -> Path:
    stub = tmp_path / ".venv/bin/mypy"
    stub.parent.mkdir(parents=True)
    stub.write_text(STUB)
    stub.chmod(0o755)
    (tmp_path / "plugins/real/scripts").mkdir(parents=True)
    (tmp_path / "plugins/real/scripts/hook.py").write_text("x = 1\n")
    (tmp_path / "plugins/removed/scripts/.mypy_cache").mkdir(parents=True)
    return tmp_path


def run_target(root: Path) -> tuple[subprocess.CompletedProcess[str], list[str]]:
    log = root / "mypy.log"
    log.touch()
    done = subprocess.run(
        ["make", "--no-print-directory", "-f", str(REPO / "Makefile"), "-C", str(root), "type-hooks"],
        capture_output=True,
        text=True,
        check=False,
        env={"PATH": "/usr/bin:/bin", "TYPE_HOOKS_LOG": str(log)},
    )
    return done, [Path(line).relative_to(root.resolve()).as_posix() for line in log.read_text().splitlines()]


def test_type_hooks_skips_a_scripts_folder_that_holds_only_a_cache(tmp_path: Path) -> None:
    done, checked = run_target(tree(tmp_path))
    assert done.returncode == 0, done.stdout + done.stderr
    assert "type-hooks: ok" in done.stdout
    assert checked == ["plugins/real/scripts"]


def test_type_hooks_still_fails_when_a_real_plugin_fails(tmp_path: Path) -> None:
    root = tree(tmp_path)
    (root / ".venv/bin/mypy").write_text('#!/bin/sh\npwd >> "$TYPE_HOOKS_LOG"\nexit 1\n')
    done, checked = run_target(root)
    assert done.returncode != 0
    assert "type-hooks: plugins/real/scripts failed" in done.stdout
    assert checked == ["plugins/real/scripts"]
