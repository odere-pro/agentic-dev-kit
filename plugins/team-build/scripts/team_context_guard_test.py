from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
import team_bash_guard

pytestmark = pytest.mark.req("AT-10")

HOOK = Path(__file__).with_name("team_bash_guard.py")
READERS = ("designer", "engineering-manager", "product-manager")


def _call(agent_type: str, command: str) -> subprocess.CompletedProcess[str]:
    event = {"tool_name": "Bash", "agent_type": agent_type, "tool_input": {"command": command}}
    return subprocess.run(
        [sys.executable, str(HOOK)], input=json.dumps(event), capture_output=True, text=True, timeout=10, check=False
    )


def _reason(done: subprocess.CompletedProcess[str]) -> str:
    decision = json.loads(done.stdout)["hookSpecificOutput"]
    assert decision["permissionDecision"] == "deny"
    return str(decision["permissionDecisionReason"])


@pytest.mark.parametrize("name", READERS)
@pytest.mark.parametrize(
    "command",
    [
        "python3 -m devkit_context for src/a/one.py --req AB-01",
        "PYTHONPATH='/opt/house rules/src' python3 -m devkit_context --json find --kind adr --tag docs",
        "uv run python -m devkit_context validate docs/adr/0001.md",
        "python3 -m devkit_context --root . tags",
        "python3 -m devkit_context check",
    ],
)
def test_a_read_only_agent_may_run_a_read_command_of_devkit_context(name: str, command: str) -> None:
    done = _call(f"team-build:{name}", command)
    assert (done.returncode, done.stdout) == (0, "")


@pytest.mark.parametrize("name", READERS)
@pytest.mark.parametrize(
    ("command", "found"),
    [
        ("python3 -m devkit_context stamp a.md --description x --tags adr", "the devkit_context command 'stamp'"),
        ("python3 -m devkit_context new-feature src/b --description x", "the devkit_context command 'new-feature'"),
        ("python3 -m devkit_context --root . restore a.md", "the devkit_context command 'restore'"),
        ("python3 -m devkit_tasks next", "a command that is not devkit_context"),
        ("make check", "a command that is not devkit_context"),
        ("python3 -m devkit_context for a.py; id", "shell syntax ';'"),
        ("python3 -m devkit_context --json", "the devkit_context command ''"),
    ],
)
def test_a_read_only_agent_gets_a_deny_for_any_other_command(name: str, command: str, found: str) -> None:
    reason = _reason(_call(f"team-build:{name}", command))
    assert reason.startswith(f"{name} runs only the read commands of devkit_context:")
    assert reason.endswith(f"Found: {found}")


def test_a_builder_agent_keeps_the_wider_python_form() -> None:
    done = _call("team-build:developer", "python3 -m devkit_context stamp a.md --description x --tags adr")
    assert (done.returncode, done.stdout) == (0, "")


def test_an_agent_of_another_plugin_is_not_limited() -> None:
    done = _call("other:designer", "npm test")
    assert (done.returncode, done.stdout) == (0, "")


def test_each_read_only_agent_is_in_the_list_that_the_lint_reads() -> None:
    assert set(READERS) == team_bash_guard.CONTEXT_AGENTS
    assert team_bash_guard.CONTEXT_AGENTS <= team_bash_guard.RESTRICTED_AGENTS
