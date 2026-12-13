from __future__ import annotations

import os
import runpy
import subprocess
import sys
from pathlib import Path

import pytest

import devkit_tasks

pytestmark = pytest.mark.req("R5-S7")

PACKAGE = Path(devkit_tasks.__file__).resolve().parent
MAIN = PACKAGE / "__main__.py"


def test_the_main_file_exits_with_the_code_of_the_cli(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "argv", ["devkit_tasks", "--help"])
    with pytest.raises(SystemExit) as stop:
        runpy.run_path(str(MAIN), run_name="__main__")
    assert stop.value.code == 0


def test_the_module_answers_help_as_a_command() -> None:
    env = {**os.environ, "PYTHONPATH": str(PACKAGE.parent)}
    done = subprocess.run(
        [sys.executable, "-m", "devkit_tasks", "--help"], capture_output=True, text=True, check=False, env=env
    )
    assert done.returncode == 0
    assert "next" in done.stdout
    assert "block" in done.stdout
