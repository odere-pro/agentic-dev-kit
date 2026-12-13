from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from devkit_lints import ste_amend, ste_commit

pytestmark = pytest.mark.req("R5-S6")
ROOT = Path(__file__).resolve().parents[4]
EXAMPLE = ROOT / "plugins/house-rules/skills/ste/examples/amend-check.md"
IDENTITY = ["-c", "user.name=ci", "-c", "user.email=ci", "-c", "commit.gpgsign=false"]
REMOTE = ("branch", "-r", "--contains", "HEAD")
STAGED = ("diff", "--cached", "--quiet")


class FakeGit:
    def __init__(self, replies: dict[tuple[str, ...], tuple[int, str]]) -> None:
        self.replies = replies
        self.calls: list[tuple[str, ...]] = []

    def __call__(self, args: tuple[str, ...]) -> tuple[int, str]:
        self.calls.append(args)
        return self.replies[args]


def check(replies: dict[tuple[str, ...], tuple[int, str]]) -> tuple[int, list[str], FakeGit]:
    git = FakeGit(replies)
    lines: list[str] = []
    code = ste_amend.amend_check(git, lines.append)
    return code, lines, git


def test_unpushed_head_and_no_staged_changes_is_ok() -> None:
    code, lines, git = check({REMOTE: (0, ""), STAGED: (0, "")})
    assert (code, lines) == (0, ["amend: ok"])
    assert git.calls == [REMOTE, STAGED]


def test_head_on_a_remote_branch_stops_the_amend() -> None:
    code, lines, _ = check({REMOTE: (0, "  origin/main\n  origin/dev\n"), STAGED: (0, "")})
    assert code == 1
    assert lines == ["amend: stop: HEAD is on a remote branch (origin/main, origin/dev)"]


def test_staged_changes_stop_the_amend() -> None:
    code, lines, _ = check({REMOTE: (0, ""), STAGED: (1, "")})
    assert (code, lines) == (1, ["amend: stop: there are staged changes"])


def test_both_reasons_are_listed() -> None:
    code, lines, _ = check({REMOTE: (0, "origin/main\n"), STAGED: (1, "")})
    assert code == 1
    assert len(lines) == 2


def test_a_git_failure_exits_2_and_names_the_command(capsys: pytest.CaptureFixture[str]) -> None:
    git = FakeGit({REMOTE: (128, ""), STAGED: (0, "")})
    code = ste_amend.amend_check(git, print)
    assert code == 2
    assert "git branch -r --contains HEAD" in capsys.readouterr().err
    other = FakeGit({REMOTE: (0, ""), STAGED: (129, "")})
    assert ste_amend.amend_check(other, print) == 2


def git_in(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *IDENTITY, *args], check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    git_in(tmp_path, "init", "-q", "-b", "main")
    (tmp_path / "a.txt").write_text("x\n")
    git_in(tmp_path, "add", "-A")
    git_in(tmp_path, "commit", "-q", "-m", "base")
    return tmp_path


def test_real_git_unpushed_head_is_ok(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert ste_commit.main(["--amend-check", "--root", str(repo)]) == 0
    assert capsys.readouterr().out == "amend: ok\n"


def test_real_git_staged_change_stops(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (repo / "b.txt").write_text("y\n")
    git_in(repo, "add", "b.txt")
    assert ste_commit.main(["--amend-check", "--root", str(repo)]) == 1
    assert capsys.readouterr().out == "amend: stop: there are staged changes\n"


def test_real_git_pushed_head_stops(
    repo: Path, tmp_path_factory: pytest.TempPathFactory, capsys: pytest.CaptureFixture[str]
) -> None:
    remote = tmp_path_factory.mktemp("remote")
    git_in(remote, "init", "-q", "--bare", "-b", "main")
    git_in(repo, "remote", "add", "origin", str(remote))
    git_in(repo, "push", "-q", "origin", "main")
    assert ste_commit.main(["--amend-check", "--root", str(repo)]) == 1
    assert capsys.readouterr().out == "amend: stop: HEAD is on a remote branch (origin/main)\n"


def test_real_git_outside_a_repo_exits_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert ste_commit.main(["--amend-check", "--root", str(tmp_path)]) == 2
    assert "ste_amend:" in capsys.readouterr().err


def test_range_and_amend_check_are_exclusive(capsys: pytest.CaptureFixture[str]) -> None:
    assert ste_commit.main(["--amend-check", "--range", "a..b"]) == 2
    assert ste_commit.main([]) == 2


def test_example_equals_the_command_output(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    text = EXAMPLE.read_text(encoding="utf-8")
    codes = []
    for staged in (False, True):
        if staged:
            (repo / "b.txt").write_text("y\n")
            git_in(repo, "add", "b.txt")
        codes.append(ste_commit.main(["--amend-check", "--root", str(repo)]))
        output = capsys.readouterr().out.rstrip("\n")
        assert f"```text\n{output}\n```" in text
    assert codes == [0, 1]
    assert "Exit code: 0." in text
    assert "Exit code: 1." in text
