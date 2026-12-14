from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.req("FM-01")

PLUGIN = Path(__file__).resolve().parents[2]
RUNS = [
    (
        "skills/frontmatter/examples/lint-frontmatter.md",
        "devkit_lints.lint_frontmatter",
        ("--root", "tests/fixtures/frontmatter/good"),
    ),
    (
        "skills/frontmatter/examples/devkit-context.md",
        "devkit_context",
        ("tags", "--root", "tests/fixtures/frontmatter/good"),
    ),
]
TIMEOUT_S = 60


def _run(module: str, args: tuple[str, ...]) -> tuple[int, str]:
    env = {**os.environ, "PYTHONPATH": str(PLUGIN / "src"), "COLUMNS": "100"}
    done = subprocess.run(
        [sys.executable, "-m", module, *args],
        cwd=PLUGIN,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=TIMEOUT_S,
    )
    return done.returncode, done.stdout.rstrip("\n")


@pytest.mark.parametrize(("example", "module", "args"), RUNS)
def test_the_example_holds_the_real_output_of_the_command(example: str, module: str, args: tuple[str, ...]) -> None:
    code, out = _run(module, args)
    text = (PLUGIN / example).read_text(encoding="utf-8")
    assert f"```text\n{out}\n```" in text
    assert f"Exit code: {code}." in text
