"""Tests for the changed-file reader."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from devkit_lints import changed_files

pytestmark = pytest.mark.req("HR-13")
IDENTITY = ["-c", "user.name=ci", "-c", "user.email=ci", "-c", "commit.gpgsign=false"]


def run_git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *IDENTITY, *args], check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    run_git(tmp_path, "init", "-q", "-b", "main")
    (tmp_path / ".gitignore").write_text("out/\n")
    (tmp_path / "keep.py").write_text("x = 1\n")
    run_git(tmp_path, "add", "-A")
    run_git(tmp_path, "commit", "-q", "-m", "base")
    return tmp_path


def write_lines(root: Path, rel: str, count: int) -> None:
    target = root / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("value = 1\n" * count)


def test_untracked_file_counts_all_its_lines(repo: Path) -> None:
    write_lines(repo, "src/new_module.py", 450)
    found = changed_files.changed_files(repo, "HEAD")
    assert [(f.path, f.added, f.untracked) for f in found] == [("src/new_module.py", 450, True)]


def test_tracked_change_counts_added_lines(repo: Path) -> None:
    write_lines(repo, "keep.py", 5)
    found = changed_files.changed_files(repo, "HEAD")
    assert [(f.path, f.added, f.untracked) for f in found] == [("keep.py", 5, False)]


def test_ignored_untracked_files_are_left_out(repo: Path) -> None:
    write_lines(repo, "out/big.py", 900)
    assert changed_files.changed_files(repo, "HEAD") == []


def test_result_is_sorted_by_path(repo: Path) -> None:
    write_lines(repo, "b.py", 1)
    write_lines(repo, "a.py", 1)
    assert [f.path for f in changed_files.changed_files(repo, "HEAD")] == ["a.py", "b.py"]


def test_unknown_base_raises_base_error(repo: Path) -> None:
    with pytest.raises(changed_files.BaseError, match="no merge base between nope and HEAD"):
        changed_files.changed_files(repo, "nope")


def test_option_like_base_raises_base_error(repo: Path) -> None:
    with pytest.raises(changed_files.BaseError, match="is not a ref"):
        changed_files.merge_base(repo, "--output=x")


def test_changed_file_reader_has_one_definition() -> None:
    sources = [
        p.read_text() for p in Path(changed_files.__file__).parent.glob("*.py") if not p.name.startswith("test_")
    ]
    assert sum(s.count("\ndef changed_files(") for s in sources) == 1
