from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

from devkit_lints import verify
from devkit_lints.changed_files import ChangedFile
from devkit_lints.red_green_record import FAILED, PASSED, Record
from devkit_lints.red_green_report import pair_report

pytestmark = pytest.mark.req("HR-37")
SKILLS = Path(__file__).resolve().parents[2] / "skills"
VERIFY_EXAMPLE = SKILLS / "verify/examples/report.md"
BUILD_EXAMPLE = SKILLS / "build-step/examples/report.md"
FILES = ("src/calc/total.py", "src/calc/tests/test_total.py")
CONFIG = '[verify]\npython = ["make lint", "make test"]\ntest = ["make lint-tests"]\n'
RESULTS = {
    "make lint": verify.Result(0, "All checks passed\n"),
    "make test": verify.Result(1, "src/calc/tests/test_total.py:14 assert 331 == 330\n"),
    "make lint-tests": verify.Result(0, "0 findings\n"),
}
TEST = "src/calc/tests/test_total.py::test_total_prints_the_sum_in_cents"


def _fences(path: Path, kind: str) -> list[str]:
    return re.findall(rf"```{kind}\n(.*?)\n```", path.read_text(encoding="utf-8"), re.DOTALL)


def _verify_output(root: Path) -> tuple[int, str]:
    (root / "devkit.toml").write_text(CONFIG, encoding="utf-8")
    lines: list[str] = []
    code = verify.main(
        ["--root", str(root)],
        runner=lambda command, _root: RESULTS[command],
        finder=lambda _root, _base: [ChangedFile(p, 1, untracked=False) for p in FILES],
        out=lines.append,
    )
    return code, "\n".join(lines)


def test_the_verify_report_example_equals_the_real_report(tmp_path: Path) -> None:
    code, output = _verify_output(tmp_path)
    assert _fences(VERIFY_EXAMPLE, "text") == [output]
    assert f"Exit code: {code}." in VERIFY_EXAMPLE.read_text(encoding="utf-8")


def test_the_build_step_example_holds_the_real_red_green_lines() -> None:
    record = Record(TEST, "REQ-1", FAILED, "2026-01-01T09:01:00+00:00", PASSED, "2026-01-01T09:02:00+00:00")
    lines, code = pair_report("REQ-1", [record])
    report = _fences(BUILD_EXAMPLE, "text")[0].splitlines()
    assert code == 0
    assert report[0] == "build-step: REQ-1"
    assert report[1 : 1 + len(lines)] == lines
    assert report[-2].startswith("verify: ")
    assert report[-1].startswith("Left: ")


def test_the_build_step_example_test_parses_and_names_the_requirement() -> None:
    tree = ast.parse(_fences(BUILD_EXAMPLE, "python")[0])
    names = [node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)]
    assert names == [TEST.rsplit("::", 1)[1]]
    assert "pytest.mark.req('REQ-1')" in ast.unparse(tree)
