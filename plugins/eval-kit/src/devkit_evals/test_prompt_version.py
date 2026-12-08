"""The report takes the prompt version from the task's code, not from a typed label."""

from __future__ import annotations

import itertools
from pathlib import Path

import pytest

from devkit_evals.cases import Case
from devkit_evals.run import main as run_main
from devkit_evals.test_runner import APP, NOW, _results, _write_app

pytestmark = pytest.mark.req("EK-01")

PROMPT_VERSION = "extract@v7"


async def right(case: Case) -> object:
    return dict(case.expected)


def _run(root: Path, *extra: str) -> int:
    argv = [
        "--app",
        APP,
        "--root",
        str(root),
        "--task",
        "devkit_evals.test_prompt_version:right",
        "--model",
        "local/fake",
        *extra,
    ]
    ticks = itertools.count()
    return run_main(argv, now=NOW, timer=lambda: float(next(ticks)))


def test_report_uses_the_prompt_version_of_the_task_module(tmp_path: Path) -> None:
    eval_dir = _write_app(tmp_path)
    assert _run(tmp_path, "--runs", "1") == 0
    assert "- Prompt version: extract@v7" in _results(eval_dir)


def test_a_matching_label_is_accepted(tmp_path: Path) -> None:
    eval_dir = _write_app(tmp_path)
    assert _run(tmp_path, "--runs", "1", "--prompt-version", "extract@v7") == 0
    assert "- Prompt version: extract@v7" in _results(eval_dir)


def test_a_label_that_differs_from_the_code_stops_the_eval(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    eval_dir = _write_app(tmp_path)
    assert _run(tmp_path, "--runs", "1", "--prompt-version", "extract@v2") == 2
    err = capsys.readouterr().err
    assert "extract@v2" in err and "extract@v7" in err
    assert not (eval_dir / "RESULTS.sample.md").exists()
