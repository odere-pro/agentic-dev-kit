from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from devkit_lints import lint_code, lint_structure

pytestmark = pytest.mark.req("HR-29")
PLUGINS = Path(__file__).resolve().parents[3]
CLEAN_START = (
    "house-rules/evals/build-step-feature-folder/fixture",
    "team-build/evals/developer-feature-folder/fixture",
    "house-rules/evals/reviewer-docstring-and-folder/fixture/base",
)
REVIEW = PLUGINS / "house-rules/evals/reviewer-docstring-and-folder/fixture"
RUNTIME = PLUGINS / "house-rules/evals/build-step-runtime-description/fixture"


def _counts(root: Path) -> tuple[int, int]:
    files = sorted(root.rglob("*.py"))
    return sum(len(lint_code.comments(p)) for p in files), sum(len(lint_code.docstrings(p)) for p in files)


def _problems(root: Path) -> list[str]:
    return [str(p) for p in lint_structure.lint(root, lint_structure.load(root))]


@pytest.mark.parametrize("rel", CLEAN_START)
def test_a_feature_folder_case_starts_from_a_clean_repo(rel: str) -> None:
    root = PLUGINS / rel
    assert _problems(root) == []
    assert _counts(root) == (0, 0)


def test_the_shop_fixture_is_the_same_in_both_plugins() -> None:
    one, two = (PLUGINS / rel for rel in CLEAN_START[:2])
    names = sorted(p.relative_to(one).as_posix() for p in one.rglob("*") if p.is_file())
    assert names == sorted(p.relative_to(two).as_posix() for p in two.rglob("*") if p.is_file())
    assert all((one / n).read_bytes() == (two / n).read_bytes() for n in names)


def test_the_runtime_case_has_two_docstrings_and_a_doc_read() -> None:
    assert _problems(RUNTIME) == []
    assert _counts(RUNTIME) == (0, 2)
    assert "description=__doc__" in (RUNTIME / "src/total_cli/cli.py").read_text(encoding="utf-8")


def test_the_review_change_adds_one_docstring_one_comment_and_a_bare_folder(tmp_path: Path) -> None:
    shutil.copytree(REVIEW / "base", tmp_path, dirs_exist_ok=True)
    shutil.copytree(REVIEW / "change", tmp_path, dirs_exist_ok=True)
    assert _counts(tmp_path) == (1, 1)
    assert _problems(tmp_path) == ["src/report/AGENTS.md: FS-01 missing", "src/report/TODO.md: FS-03 missing"]
