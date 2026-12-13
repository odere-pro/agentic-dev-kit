from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

from devkit_lints import lint_code, lint_structure

pytestmark = pytest.mark.req("HR-29")
FIXTURES = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "lints"
CODE_SET: list[dict[str, Any]] = yaml.safe_load((FIXTURES / "golden_lint_code.yaml").read_text(encoding="utf-8"))
STRUCTURE_SET: list[dict[str, Any]] = yaml.safe_load(
    (FIXTURES / "golden_lint_structure.yaml").read_text(encoding="utf-8")
)["cases"]
CODE_KINDS = {"module", "class", "function", "method", "attribute", "multiline", "stray", "comment", "directive"}
STRUCTURE_CODES = {f"FS-0{n}" for n in range(1, 8)}
HARD_NEGATIVES_MIN = 5


def _ids(rows: list[dict[str, Any]]) -> list[str]:
    return [row["case"] for row in rows]


def test_the_code_set_covers_each_kind_and_has_hard_negatives() -> None:
    kinds = {row["kind"] for row in CODE_SET}
    assert kinds >= CODE_KINDS
    negatives = [row for row in CODE_SET if row["comments"] == 0 and row["docstrings"] == 0]
    assert len(negatives) >= HARD_NEGATIVES_MIN
    assert len(set(_ids(CODE_SET))) == len(CODE_SET)


@pytest.mark.parametrize("row", CODE_SET, ids=_ids(CODE_SET))
def test_lint_code_gives_the_labelled_counts(row: dict[str, Any], tmp_path: Path) -> None:
    path = tmp_path / "sample.py"
    path.write_text(row["source"], encoding="utf-8")
    found = lint_code.docstrings(path)
    assert (len(lint_code.comments(path)), len(found), sum(size for _, size in found)) == (
        row["comments"],
        row["docstrings"],
        row["lines"],
    )


def test_the_structure_set_covers_each_code_and_has_clean_trees() -> None:
    codes = {line.split(": ")[1].split()[0] for row in STRUCTURE_SET for line in row["expected"]}
    assert codes == STRUCTURE_CODES
    assert sum(1 for row in STRUCTURE_SET if not row["expected"]) >= HARD_NEGATIVES_MIN
    assert len(set(_ids(STRUCTURE_SET))) == len(STRUCTURE_SET)


@pytest.mark.parametrize("row", STRUCTURE_SET, ids=_ids(STRUCTURE_SET))
def test_lint_structure_gives_the_labelled_problems(row: dict[str, Any], tmp_path: Path) -> None:
    (tmp_path / "devkit.toml").write_text(row.get("config", ""), encoding="utf-8")
    for rel, text in row["files"].items():
        target = tmp_path / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    problems = lint_structure.lint(tmp_path, lint_structure.load(tmp_path))
    assert [str(p) for p in problems] == row["expected"]
