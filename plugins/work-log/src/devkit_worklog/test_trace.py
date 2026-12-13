from __future__ import annotations

from pathlib import Path

import pytest

from devkit_worklog import trace
from devkit_worklog.trace import Requirement, eval_results, evals_by_req, status

pytestmark = pytest.mark.req("SO-07")

RESULTS = """# Results

| Metric | Req | Target | Value | Status |
|---|---|---|---|---|
| recall | A-M1, A-M2 | >= 0.9 | 0.95 | PASS |
| f1 | A-M3 | >= 0.9 | - | NO DATA |
| p | A-M4 | >= 0.9 | 0.1 | FAIL |

After the table.
"""


def test_tests_are_found_by_their_requirement_mark(tmp_path: Path) -> None:
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests/test_a.py").write_text("@pytest.mark.req(\"A-M1\")\n@pytest.mark.req('A-M2')\n")
    (tmp_path / "tests/helper.py").write_text('@pytest.mark.req("A-M9")\n')
    (tmp_path / ".venv").mkdir()
    (tmp_path / ".venv/test_x.py").write_text('@pytest.mark.req("A-M8")\n')
    assert trace.tests_by_req(tmp_path) == {"A-M1": ["tests/test_a.py"], "A-M2": ["tests/test_a.py"]}


def test_eval_ids_and_results_are_read(tmp_path: Path) -> None:
    (tmp_path / "t.yaml").write_text("metrics:\n  r: {req: [A-M1, A-M2]}\n  f: {req: A-M3}\n")
    (tmp_path / "R.md").write_text(RESULTS)
    assert evals_by_req(tmp_path / "t.yaml") == {"A-M1", "A-M2", "A-M3"}
    assert evals_by_req(tmp_path / "none.yaml") == set()
    assert eval_results(tmp_path / "R.md") == {
        "A-M1": ["PASS"],
        "A-M2": ["PASS"],
        "A-M3": ["NO DATA"],
        "A-M4": ["FAIL"],
    }
    assert eval_results(tmp_path / "none.md") is None


@pytest.mark.parametrize(
    ("verify", "tests", "evals", "results", "want"),
    [
        ("demo", [], set(), None, "demo only"),
        ("test", [], set(), None, "not built"),
        ("test", ["t"], set(), None, "traced"),
        ("test + eval", ["t"], set(), None, "no threshold"),
        ("eval", [], set(), None, "not built"),
        ("eval", [], {"A-M1"}, None, "eval not run"),
        ("eval", [], {"A-M1"}, {"A-M1": ["FAIL"]}, "eval failed"),
        ("eval", [], {"A-M1"}, {"A-M1": ["NO DATA"]}, "eval no data"),
        ("eval", [], {"A-M1"}, {"A-M1": ["PASS"]}, "traced"),
    ],
)
def test_status_of_one_requirement(
    verify: str, tests: list[str], evals: set[str], results: dict[str, list[str]] | None, want: str
) -> None:
    assert status(Requirement("A-M1", "text", verify), tests, evals, results) == want
