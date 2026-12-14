from __future__ import annotations

import os
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pytest

from devkit_context.git import Git

IDENTITY = ["-c", "user.name=ci", "-c", "user.email=ci", "-c", "commit.gpgsign=false"]


def run_git(root: Path, *args: str, when: str = "2026-12-08T15:23:51Z") -> None:
    env = {**os.environ, "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when}
    subprocess.run(["git", "-C", str(root), *IDENTITY, *args], check=True, capture_output=True, env=env)


@pytest.mark.req("FM-09")
def test_frontmatter_git_gives_the_first_commit_time_and_the_committed_text(tmp_path: Path) -> None:
    run_git(tmp_path, "init", "-q", "-b", "main")
    (tmp_path / "doc.md").write_text("one\n")
    run_git(tmp_path, "add", "-A")
    run_git(tmp_path, "commit", "-q", "-m", "one")
    (tmp_path / "doc.md").write_text("two\n")
    run_git(tmp_path, "commit", "-q", "-am", "two", when="2026-12-10T00:00:00Z")
    git = Git(tmp_path)
    assert git.first_time("doc.md") == datetime(2026, 12, 8, 15, 23, 51, tzinfo=UTC)
    assert git.show("HEAD", "doc.md") == "two\n"
    assert git.show("HEAD~1", "doc.md") == "one\n"
    assert git.show("HEAD", "new.md") is None
    assert git.first_time("new.md") is None


@pytest.mark.req("FM-09")
def test_frontmatter_git_outside_a_repo_knows_no_file(tmp_path: Path) -> None:
    git = Git(tmp_path / "missing")
    assert git.first_time("doc.md") is None
    assert git.show("HEAD", "doc.md") is None


@pytest.mark.req("FM-06")
def test_frontmatter_git_reads_paths_from_a_root_below_the_repo_top(tmp_path: Path) -> None:
    run_git(tmp_path, "init", "-q", "-b", "main")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "doc.md").write_text("one\n")
    run_git(tmp_path, "add", "-A")
    run_git(tmp_path, "commit", "-q", "-m", "one")
    git = Git(tmp_path / "sub")
    assert git.show("HEAD", "doc.md") == "one\n"
    assert git.first_time("doc.md") == datetime(2026, 12, 8, 15, 23, 51, tzinfo=UTC)
    assert git.has_ref("HEAD")
    assert not git.has_ref("no-such-ref")
