from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from devkit_lints import verify
from devkit_lints.changed_files import ChangedFile

pytestmark = pytest.mark.req("R5-S1")
ROOT = Path(__file__).resolve().parents[4]
EXAMPLE = ROOT / "plugins/house-rules/skills/verify/examples/list.md"
IDENTITY = ["-c", "user.name=ci", "-c", "user.email=ci", "-c", "commit.gpgsign=false"]


class FakeRunner:
    def __init__(self, results: dict[str, verify.Result] | None = None) -> None:
        self.results = results or {}
        self.calls: list[str] = []

    def __call__(self, command: str, root: Path) -> verify.Result:
        self.calls.append(command)
        return self.results.get(command, verify.Result(0, "line one\nAll good\n"))


def finder(*paths: str) -> verify.Finder:
    def find(root: Path, base: str) -> list[ChangedFile]:
        return [ChangedFile(p, 1, untracked=False) for p in paths]

    return find


def run(tmp_path: Path, paths: list[str], runner: FakeRunner, *extra: str, config: str = "") -> tuple[int, str]:
    (tmp_path / "devkit.toml").write_text(config)
    lines: list[str] = []
    code = verify.main(["--root", str(tmp_path), *extra], runner=runner, finder=finder(*paths), out=lines.append)
    return code, "\n".join(lines)


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("src/a/total.py", ("python",)),
        ("src/a/test_total.py", ("python", "test")),
        ("README.md", ("markdown",)),
        ("plugins/x/skills/y/SKILL.md", ("markdown", "skill")),
        ("plugins/x/evals/case/case.yaml", ("skill", "data")),
        ("tests/fixtures/rows.csv", ("test", "data")),
        ("logo.png", ()),
    ],
)
def test_path_kinds(path: str, expected: tuple[str, ...]) -> None:
    assert verify.kinds(path) == expected


def test_python_change_runs_each_default_command_once(tmp_path: Path) -> None:
    runner = FakeRunner()
    code, text = run(tmp_path, ["src/a.py", "src/b.py"], runner)
    assert code == 0
    assert runner.calls == [
        "make test",
        "make lint",
        "make type",
        "make lint-code",
        "make lint-size",
        "make lint-imports",
    ]
    assert text.splitlines()[0] == "verify: 2 files changed (src/a.py, src/b.py)"
    assert "PASS make test (All good)" in text
    assert text.splitlines()[-1] == "Left: nothing"


def test_shared_command_of_two_kinds_runs_once(tmp_path: Path) -> None:
    runner = FakeRunner()
    config = '[verify]\npython = ["make x"]\nmarkdown = ["make x", "make y"]\n'
    run(tmp_path, ["a.py", "b.md"], runner, config=config)
    assert runner.calls == ["make x", "make y"]


def test_failed_command_is_reported_with_last_line_and_exit_1(tmp_path: Path) -> None:
    fail = verify.Result(1, "noise\nsrc/a.py:14 assert 331 == 330\n")
    runner = FakeRunner({"make test": fail})
    code, text = run(tmp_path, ["src/a.py"], runner)
    assert code == 1
    assert "FAIL make test: src/a.py:14 assert 331 == 330" in text
    assert text.splitlines()[-1] == "Left: fix the failed checks and run them again: make test"
    assert "PASS make lint (All good)" in text


def test_silent_pass_shows_ok(tmp_path: Path) -> None:
    runner = FakeRunner({"make lint-tests": verify.Result(0, "")})
    _, text = run(tmp_path, ["src/test_a.py"], runner)
    assert "PASS make lint-tests (ok)" in text


def test_list_runs_nothing_and_prints_commands(tmp_path: Path) -> None:
    runner = FakeRunner()
    code, text = run(tmp_path, ["README.md"], runner, "--list")
    assert code == 0
    assert runner.calls == []
    assert text.splitlines() == ["verify: 1 files changed (README.md)", "make lint-style", "make lint-links"]


def test_all_runs_only_the_full_gate(tmp_path: Path) -> None:
    runner = FakeRunner()
    code, _ = run(tmp_path, ["src/a.py"], runner, "--all")
    assert code == 0
    assert runner.calls == ["make check"]


def test_project_can_override_a_command_list_and_the_gate(tmp_path: Path) -> None:
    runner = FakeRunner()
    config = '[verify]\npython = ["just test"]\nfull = "just gate"\n'
    run(tmp_path, ["a.py"], runner, config=config)
    run(tmp_path, ["a.py"], runner, "--all", config=config)
    assert runner.calls == ["just test", "just gate"]


def test_no_changed_files_run_nothing(tmp_path: Path) -> None:
    runner = FakeRunner()
    code, text = run(tmp_path, [], runner)
    assert (code, runner.calls) == (0, [])
    assert text == "verify: 0 files changed\nLeft: nothing"


def test_files_without_a_kind_point_at_the_full_gate(tmp_path: Path) -> None:
    runner = FakeRunner()
    code, text = run(tmp_path, ["logo.png"], runner)
    assert (code, runner.calls) == (0, [])
    assert text.splitlines()[-1] == "Left: no check maps to these files; run make check"


def test_long_file_list_is_cut(tmp_path: Path) -> None:
    paths = [f"f{n}.png" for n in range(8)]
    _, text = run(tmp_path, paths, FakeRunner())
    assert text.splitlines()[0] == "verify: 8 files changed (f0.png, f1.png, f2.png, f3.png, f4.png, +3 more)"


@pytest.mark.parametrize(
    "config",
    ['[verify]\npython = "make test"\n', '[verify]\nfull = ["make check"]\n', '[verify]\npython = [" "]\n'],
)
def test_bad_settings_exit_2(tmp_path: Path, config: str, capsys: pytest.CaptureFixture[str]) -> None:
    runner = FakeRunner()
    code, _ = run(tmp_path, ["a.py"], runner, config=config)
    assert (code, runner.calls) == (2, [])
    assert "verify:" in capsys.readouterr().err


def test_git_failure_exits_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code = verify.main(["--root", str(tmp_path), "--base", "nope"], runner=FakeRunner())
    assert code == 2
    assert "verify:" in capsys.readouterr().err


def test_real_runner_reports_exit_code_and_output(tmp_path: Path) -> None:
    ok = verify.run_command("git --version", tmp_path)
    gone = verify.run_command("no-such-tool-here", tmp_path)
    assert (ok.code, ok.output.startswith("git version")) == (0, True)
    assert gone.code == 127
    assert "no-such-tool-here" in gone.output


def git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *IDENTITY, *args], check=True, capture_output=True)


def test_list_example_equals_the_command_output(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    git(tmp_path, "init", "-q", "-b", "main")
    (tmp_path / "keep.txt").write_text("x\n")
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-q", "-m", "base")
    for rel in ("README.md", "src/calc/total.py", "src/calc/tests/test_total.py"):
        target = tmp_path / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("x = 1\n")
    code = verify.main(["--root", str(tmp_path), "--list"])
    output = capsys.readouterr().out.rstrip("\n")
    text = EXAMPLE.read_text(encoding="utf-8")
    assert f"```text\n{output}\n```" in text
    assert f"Exit code: {code}." in text
