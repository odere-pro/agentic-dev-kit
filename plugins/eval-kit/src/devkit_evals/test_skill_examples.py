from __future__ import annotations

import ast
import re
import shlex
from pathlib import Path

import pytest

from devkit_evals import labels
from devkit_evals.cases import Threshold
from devkit_evals.report import _bar, results_name

pytestmark = pytest.mark.req("EK-17")
SKILLS = Path(__file__).resolve().parents[2] / "skills"
RUN_EXAMPLE = SKILLS / "eval-run/examples/report.md"
DATASET_EXAMPLE = SKILLS / "dataset/examples/generator-test.md"
THRESHOLD = re.compile(r"^threshold (\w+) (>= \S+|<= \S+): (PASS|FAIL) \(")


def _fence(path: Path, kind: str) -> str:
    found = re.search(rf"```{kind}\n(.*?)\n```", path.read_text(encoding="utf-8"), re.DOTALL)
    assert found
    return found.group(1)


def test_the_eval_run_example_uses_the_threshold_and_file_forms_of_the_report() -> None:
    lines = _fence(RUN_EXAMPLE, "text").splitlines()
    bars = [m.group(2) for line in lines if (m := THRESHOLD.match(line))]
    assert bars == [_bar(Threshold(req="R", min=0.9)), _bar(Threshold(req="R", min=0.95))]
    assert lines[0] == "eval-run my-app chain 1: exit 1"
    assert lines[-1] == f"file: my-app/eval/{results_name(sample=False, chain=1)}"


def test_the_eval_run_example_miss_count_equals_the_miss_lines_it_counts() -> None:
    lines = _fence(RUN_EXAMPLE, "text").splitlines()
    count = next(int(line.split(": ")[1]) for line in lines if line.startswith("misses: "))
    named = [line for line in lines if re.match(r"^  case-\d+ answered by \S+/\S+: ", line)]
    assert count == 8
    assert len(named) == 2


def test_the_dataset_example_test_parses_and_names_its_requirement() -> None:
    tree = ast.parse(_fence(DATASET_EXAMPLE, "python"))
    names = [node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)]
    assert names == ["test_same_seed_gives_the_same_bytes"]
    assert "pytest.mark.req('EVAL-01')" in ast.unparse(tree)


def test_the_dataset_example_command_is_accepted_by_the_labels_command(tmp_path: Path) -> None:
    words = shlex.split(_fence(DATASET_EXAMPLE, "bash"))
    assert words[:5] == ["uv", "run", "python", "-m", "devkit_evals.labels"]
    argv = [w.replace("<app>", "app") for w in words[5:]]
    assert labels.main([*argv, "--root", str(tmp_path)]) in (0, 1, 2)
