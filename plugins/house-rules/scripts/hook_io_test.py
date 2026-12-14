from __future__ import annotations

import io
import json
import os
import sys
import tempfile
from collections.abc import Callable, Mapping
from pathlib import Path

import pytest

import hook_io
from hook_io import HookError, Outcome

pytestmark = pytest.mark.req("HR-HOOK-IO")
Reader = Callable[[], str]


def test_reads_a_nested_text_field() -> None:
    event = hook_io.read_event('{"tool_input": {"file_path": "a.py"}}')
    assert event.text("tool_input", "file_path") == "a.py"


def test_reads_missing_null_and_wrong_typed_fields_as_empty() -> None:
    event = hook_io.read_event('{"a": null, "b": 3, "c": {"d": [1]}}')
    assert [event.text("a"), event.text("b"), event.text("c", "d"), event.text("x", "y")] == ["", "", "", ""]


@pytest.mark.parametrize("raw", ["not json", "[1, 2]", ""])
def test_refuses_input_that_is_not_a_json_object(raw: str) -> None:
    with pytest.raises(HookError) as caught:
        hook_io.read_event(raw)
    assert caught.value.code == "unreadable-input"


def test_renders_nothing_for_silence() -> None:
    assert hook_io.render(hook_io.SILENT, "Stop") == ""


def test_renders_a_block_with_its_reason() -> None:
    assert json.loads(hook_io.render(hook_io.block("fix it"), "Stop")) == {"decision": "block", "reason": "fix it"}


@pytest.mark.parametrize("verdict", ["allow", "ask", "deny"])
def test_renders_a_permission_decision_for_pre_tool_use(verdict: str) -> None:
    out = json.loads(hook_io.render(Outcome(verdict, "why"), "PreToolUse"))  # type: ignore[arg-type]
    specific = {"hookEventName": "PreToolUse", "permissionDecision": verdict, "permissionDecisionReason": "why"}
    assert out == {"hookSpecificOutput": specific}


def test_refuses_a_permission_decision_on_another_event() -> None:
    with pytest.raises(ValueError, match="PreToolUse"):
        hook_io.render(hook_io.deny("no"), "PostToolUse")


def test_renders_context_and_notice() -> None:
    out = json.loads(hook_io.render(Outcome(context="ctx", notice="note"), "PostToolUse"))
    assert out == {
        "systemMessage": "note",
        "hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": "ctx"},
    }


def test_clips_long_text_below_the_platform_cap() -> None:
    reason = json.loads(hook_io.render(hook_io.block("x" * 20_000), "Stop"))["reason"]
    assert len(reason) == hook_io.MAX_TEXT and reason.endswith(hook_io.CUT)


def test_a_failure_line_has_code_detail_and_fix_on_one_short_line() -> None:
    line = hook_io.failure_line("h", HookError("tool-missing", "ruff\ncannot  start " + "y" * 900, "Install ruff"))
    assert line.startswith("h: tool-missing: ruff cannot start") and "\n" not in line
    assert len(line) <= hook_io.MAX_MESSAGE


def test_a_bug_is_named_by_type_and_place_only() -> None:
    table: dict[str, str] = {}
    try:
        table.pop("secret value")
    except KeyError as error:
        found = hook_io.diagnose(error)
    assert found.code == "internal-error" and "secret value" not in found.detail
    assert found.detail.startswith("KeyError at hook_io_test.py:")


def test_a_hook_error_passes_through_diagnose() -> None:
    error = HookError("tool-timeout", "ruff ran over 4 s")
    assert hook_io.diagnose(error) is error


def test_keeps_a_traceback_in_a_private_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    where = hook_io.keep_traceback("h", ValueError("boom"))
    path = Path(where.removeprefix("traceback in "))
    assert "ValueError: boom" in path.read_text(encoding="utf-8")
    assert path.stat().st_mode & 0o077 == 0


def _run(monkeypatch: pytest.MonkeyPatch, raw: bytes, env: Mapping[str, str]) -> tuple[Reader, Reader]:
    out, err = io.StringIO(), io.StringIO()
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(raw)))
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(sys, "stderr", err)
    monkeypatch.setattr(os, "environ", dict(env))
    return out.getvalue, err.getvalue


def test_run_exits_zero_with_the_rendered_answer(monkeypatch: pytest.MonkeyPatch) -> None:
    out, err = _run(monkeypatch, b"{}", {})
    assert hook_io.run("h", "Stop", lambda raw, env: hook_io.warn("hi"), "continue") == 0
    assert json.loads(out()) == {"systemMessage": "hi"} and err() == ""


@pytest.mark.parametrize(("policy", "code"), [("continue", 1), ("block", 2)])
def test_run_exits_with_the_policy_code_on_failure(monkeypatch: pytest.MonkeyPatch, policy: str, code: int) -> None:
    def broken(raw: str, env: Mapping[str, str]) -> Outcome:
        raise HookError("tool-missing", "git cannot be started", "Install git")

    out, err = _run(monkeypatch, b"{}", {})
    assert hook_io.run("h", "Stop", broken, policy) == code  # type: ignore[arg-type]
    assert out() == "" and err() == "h: tool-missing: git cannot be started. Install git.\n"


def test_run_decodes_odd_bytes_without_crashing(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[str] = []

    def keep(raw: str, env: Mapping[str, str]) -> Outcome:
        seen.append(raw)
        return hook_io.SILENT

    out, _ = _run(monkeypatch, b'{"a": "\xff"}', {})
    assert hook_io.run("h", "Stop", keep, "continue") == 0
    assert len(seen) == 1 and out() == ""


def test_run_with_debug_on_says_where_the_traceback_is(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))

    def broken(raw: str, env: Mapping[str, str]) -> Outcome:
        raise RuntimeError("x")

    _, err = _run(monkeypatch, b"{}", {hook_io.DEBUG_ENV: "1"})
    assert hook_io.run("h", "Stop", broken, "continue") == 1
    assert f"h: traceback in {tmp_path}" in err()


def _tool(folder: Path, name: str, mode: int = 0o755) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    tool = folder / name
    tool.write_text("#!/bin/sh\nexit 0\n")
    tool.chmod(mode)
    return tool


def test_finds_a_tool_in_the_project_venv_only_when_it_runs(tmp_path: Path) -> None:
    assert hook_io.venv_tool("ruff", tmp_path) is None
    tool = _tool(tmp_path / ".venv/bin", "ruff", 0o644)
    assert hook_io.venv_tool("ruff", tmp_path) is None
    tool.chmod(0o755)
    assert hook_io.venv_tool("ruff", tmp_path) == tool


def test_a_path_tool_inside_the_project_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    planted = _tool(tmp_path / "proj/bin", "git")
    outside = _tool(tmp_path / "usr/bin", "git")
    monkeypatch.setenv("PATH", str(planted.parent))
    assert hook_io.path_tool("git", tmp_path / "proj") is None
    monkeypatch.setenv("PATH", str(outside.parent))
    assert hook_io.path_tool("git", tmp_path / "proj") == outside


def test_git_runs_no_program_from_the_repo_settings() -> None:
    argv = hook_io.git_argv(Path("/usr/bin/git"), "status")
    assert argv == ["/usr/bin/git", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null", "status"]


def test_run_tool_names_a_tool_that_cannot_start(tmp_path: Path) -> None:
    with pytest.raises(HookError) as caught:
        hook_io.run_tool([str(tmp_path / "nope")], tmp_path, 1)
    assert (caught.value.code, caught.value.detail) == ("tool-missing", "nope cannot be started")


def test_run_tool_names_a_tool_that_ran_over_its_deadline(tmp_path: Path) -> None:
    with pytest.raises(HookError) as caught:
        hook_io.run_tool([sys.executable, "-c", "while True: pass"], tmp_path, 0)
    assert caught.value.code == "tool-timeout"


def test_run_tool_returns_a_non_zero_exit_for_the_caller_to_judge(tmp_path: Path) -> None:
    done = hook_io.run_tool([sys.executable, "-c", "import sys; print('out'); sys.exit(3)"], tmp_path, 5)
    assert (done.returncode, done.stdout) == (3, "out\n")


def test_the_project_root_is_the_variable_when_the_session_is_inside_it(tmp_path: Path) -> None:
    env = {"CLAUDE_PROJECT_DIR": str(tmp_path)}
    assert hook_io.project_root(str(tmp_path / "sub"), env) == tmp_path
    assert hook_io.project_root("", env) == tmp_path


@pytest.mark.parametrize("case", ["unset", "outside", "relative", "missing"])
def test_the_project_root_is_nothing_without_the_variable_or_outside_it(tmp_path: Path, case: str) -> None:
    (tmp_path / "proj").mkdir()
    env = {
        "unset": {},
        "outside": {"CLAUDE_PROJECT_DIR": str(tmp_path / "proj")},
        "relative": {"CLAUDE_PROJECT_DIR": "proj"},
        "missing": {"CLAUDE_PROJECT_DIR": str(tmp_path / "gone")},
    }[case]
    cwd = str(tmp_path / "other") if case == "outside" else ""
    assert hook_io.project_root(cwd, env) is None


@pytest.mark.parametrize(
    "command",
    [
        "python3 -m devkit_tasks run-gate --profile plan/PROFILE.md --lane code",
        "PYTHONPATH='/opt/it'\\''s/src' python3 -m devkit_tasks write --append -- 'plan/LOG.md' '$(touch x); a | b'",
        "uv run python -m pytest -q",
        "make check",
        'git diff --stat -- "src/a b.py"',
        "git log -1 --format=%s",
        'python3 -c "import sys; print(sys.argv)"',
    ],
)
def test_bash_form_allows_one_python_make_or_git_read_call(command: str) -> None:
    assert hook_io.bash_form_problem(command) is None


@pytest.mark.parametrize(
    ("command", "problem"),
    [
        ("make check; rm -rf out", "shell syntax ';'"),
        ("python3 -m x | tee log", "shell syntax '|'"),
        ("python3 -m x > log", "shell syntax '>'"),
        ("make check && git push", "shell syntax '&'"),
        ("python3 -m x $(cat f)", "shell syntax '$'"),
        ('python3 -m x "$HOME"', "shell syntax '$'"),
        ("python3 -m x `id`", "shell syntax '`'"),
        ("make check\nrm -rf out", "shell syntax '\\n'"),
        ("python3 -m x 'open", "an open quote"),
        ("npm test", "the program 'npm'"),
        ("git push origin main", "the program 'git push'"),
        ("git commit -m x", "the program 'git commit'"),
        ("FOO=1 python3 -m x", "the setting 'FOO'"),
        ("", "no program"),
    ],
)
def test_bash_form_names_the_problem_of_any_other_command(command: str, problem: str) -> None:
    assert hook_io.bash_form_problem(command) == problem


HINT = "Run a project command as python3 -m devkit_tasks run '<command>'."


@pytest.mark.parametrize(
    ("agent_type", "command", "verdict"),
    [
        ("team-build:developer", "npm test", "deny"),
        ("developer", "npm test", "deny"),
        ("team-build:developer", "python3 -m devkit_tasks run 'npm test'", None),
        ("other-plugin:developer", "npm test", None),
        ("", "npm test", None),
        ("team-build:designer", "npm test", None),
    ],
)
def test_guard_bash_denies_only_a_listed_agent_of_the_plugin(agent_type: str, command: str, verdict: str) -> None:
    raw = json.dumps({"tool_name": "Bash", "agent_type": agent_type, "tool_input": {"command": command}})
    outcome = hook_io.guard_bash(raw, "team-build", frozenset({"developer"}), HINT)
    assert outcome.verdict == verdict
    if verdict:
        assert outcome.reason == (
            "developer may run only python3, PYTHONPATH=<path> python3, uv run python, make or git status, diff, "
            "log or show, as one command with no shell syntax. Run a project command as "
            "python3 -m devkit_tasks run '<command>'. Found: the program 'npm'"
        )


def test_guard_bash_stays_silent_for_another_tool() -> None:
    raw = json.dumps({"tool_name": "Read", "agent_type": "developer", "tool_input": {"command": "npm test"}})
    assert hook_io.guard_bash(raw, "team-build", frozenset({"developer"}), HINT) == hook_io.SILENT
