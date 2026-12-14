from __future__ import annotations

from pathlib import Path

import pytest

from devkit_lints import lint_drift

pytestmark = pytest.mark.req("HR-39")
FENCE = "`" * 3


def _codes(text: str) -> list[str]:
    return [p.split(": ")[1].split()[0] for p in lint_drift.line_problems("doc.md", text)]


def test_a_word_line_cite_is_drift() -> None:
    assert _codes("The rule is in `src/a.py` line 12.") == ["DR-01"]
    assert _codes("See `a.py`, lines 3 to 5.") == ["DR-01"]


def test_a_colon_line_cite_without_a_hash_is_drift() -> None:
    assert _codes("See `src/a.py:12`.") == ["DR-02"]
    assert _codes("See `src/a.py:12-14`.") == ["DR-02"]


def test_a_hashed_cite_and_a_symbol_cite_are_fine() -> None:
    assert _codes("See `src/a.py:12#0a1b2c3d`.") == []
    assert _codes("See `parse` in `src/a.py`.") == []
    assert _codes("Line 9 of the brief says so.") == []


def test_a_cite_in_a_code_block_is_fine() -> None:
    assert _codes(f"{FENCE}text\n`src/a.py` line 12\n{FENCE}\n") == []


def test_a_cite_in_a_table_row_is_drift() -> None:
    assert _codes("| Item | `src/a.py` line 4 says so |") == ["DR-01"]


def test_the_problem_names_the_file_and_the_line() -> None:
    problem = lint_drift.line_problems("doc.md", "Intro.\n\nSee `a.py:7`.")[0]

    assert problem.startswith("doc.md:3: DR-02 ")


def _repo(root: Path, config: str = "") -> Path:
    (root / "devkit.toml").write_text(f"[project]\napps = []\n\n[lints]\n{config}\n", encoding="utf-8")
    (root / "docs").mkdir()
    (root / "docs" / "guide.md").write_text("See `a.py:7`.\n", encoding="utf-8")
    (root / "docs" / "record.md").write_text("On that day `a.py:9` failed.\n", encoding="utf-8")
    return root


def test_main_names_each_problem_and_exits_one(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert lint_drift.main(["--root", str(_repo(tmp_path))]) == 1
    out = capsys.readouterr().out
    assert "docs/guide.md:1: DR-02" in out
    assert "lint-drift: 2 problems in 2 files" in out


def test_drift_skip_leaves_out_a_dated_record(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = _repo(tmp_path, 'drift_skip = ["docs/record.md"]')

    assert lint_drift.main(["--root", str(root)]) == 1
    assert "lint-drift: 1 problems in 1 files" in capsys.readouterr().out


def test_a_clean_repo_exits_zero(tmp_path: Path) -> None:
    root = _repo(tmp_path, 'drift_skip = ["docs/*"]')

    assert lint_drift.main(["--root", str(root)]) == 0


def test_a_bad_drift_skip_exits_two(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert lint_drift.main(["--root", str(_repo(tmp_path, "drift_skip = 3"))]) == 2
    assert "drift_skip" in capsys.readouterr().err


@pytest.mark.req("HR-41")
def test_the_writing_rules_hold_the_facts_part() -> None:
    writing = (Path(lint_drift.__file__).resolve().parents[2] / "rules" / "writing.md").read_text(encoding="utf-8")
    facts = writing.split("## Facts", 1)[1].split("\n## ", 1)[0]
    assert "One home for each fact" in facts
    assert "Cite a symbol, not a line" in facts
    assert "lint_drift" in facts
