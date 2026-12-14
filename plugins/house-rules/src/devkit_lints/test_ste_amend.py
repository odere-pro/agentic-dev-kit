from __future__ import annotations

import shutil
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


AMEND = ("commit", "--amend", "--only", "-F")


def test_amend_runs_the_check_then_one_argv_commit(tmp_path: Path) -> None:
    message = tmp_path / "msg.txt"
    message.write_text("fix: name the tool\n")
    git = FakeGit({REMOTE: (0, ""), STAGED: (0, ""), (*AMEND, str(message)): (0, "")})
    lines: list[str] = []
    assert ste_amend.amend(git, message, lines.append) == 0
    assert git.calls == [REMOTE, STAGED, (*AMEND, str(message))]
    assert lines == ["amend: ok", "amend: done"]


def test_amend_stops_without_a_commit_when_the_check_stops(tmp_path: Path) -> None:
    message = tmp_path / "msg.txt"
    message.write_text("fix: x\n")
    git = FakeGit({REMOTE: (0, "origin/main\n"), STAGED: (0, "")})
    assert ste_amend.amend(git, message, print) == 1
    assert git.calls == [REMOTE, STAGED]


def test_amend_without_a_message_file_or_with_a_git_failure_exits_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "none.txt"
    git = FakeGit({REMOTE: (0, ""), STAGED: (0, "")})
    assert ste_amend.amend(git, missing, print) == 2
    assert git.calls == []
    message = tmp_path / "msg.txt"
    message.write_text("fix: x\n")
    failing = FakeGit({REMOTE: (0, ""), STAGED: (0, ""), (*AMEND, str(message)): (1, "")})
    assert ste_amend.amend(failing, message, print) == 2
    assert "git commit --amend --only -F failed (exit 1)" in capsys.readouterr().err


def test_real_git_amend_changes_only_the_message(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_COMMITTER_NAME", "ci")
    monkeypatch.setenv("GIT_COMMITTER_EMAIL", "ci")
    (repo / "c.txt").write_text("not staged\n")
    message = repo.parent / "message.txt"
    message.write_text("fix: name the base file\n")
    assert ste_commit.main(["--amend", str(message), "--root", str(repo)]) == 0
    log = subprocess.run(["git", "-C", str(repo), "log", "-1", "--format=%s"], capture_output=True, text=True)
    assert log.stdout == "fix: name the base file\n"
    shown = subprocess.run(["git", "-C", str(repo), "show", "--name-only", "--format="], capture_output=True, text=True)
    assert shown.stdout.split() == ["a.txt"]
    assert capsys.readouterr().out == "amend: ok\namend: done\n"


def test_amend_is_exclusive_with_range_and_amend_check(capsys: pytest.CaptureFixture[str]) -> None:
    assert ste_commit.main(["--amend", "m.txt", "--amend-check"]) == 2
    assert ste_commit.main(["--amend", "m.txt", "--range", "a..b"]) == 2


def test_the_git_option_names_the_git_program(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert ste_commit.main(["--amend-check", "--root", str(repo), "--git", "no-such-git-program"]) == 2
    assert ste_commit.main(["--amend-check", "--root", str(repo), "--git", shutil.which("git") or "git"]) == 0
    assert capsys.readouterr().out == "amend: ok\n"
