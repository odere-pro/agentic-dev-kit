from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

import hook_io

pytestmark = pytest.mark.req("SO-05")

HOOK = Path(__file__).with_name("regcheck_bash_guard.py")


def _call(agent_type: str, command: str) -> subprocess.CompletedProcess[str]:
    event = {"tool_name": "Bash", "agent_type": agent_type, "tool_input": {"command": command}}
    return subprocess.run(
        [sys.executable, str(HOOK)], input=json.dumps(event), capture_output=True, text=True, timeout=10, check=False
    )


def test_the_hook_denies_a_shell_command_of_a_listed_agent() -> None:
    done = _call("reg-check:compliance-officer", "npm test | tee log")
    assert done.returncode == 0
    decision = json.loads(done.stdout)["hookSpecificOutput"]
    assert decision["permissionDecision"] == "deny"
    assert decision["permissionDecisionReason"].endswith("Found: shell syntax '|'")


@pytest.mark.parametrize(
    ("agent_type", "command"), [("reg-check:compliance-officer", "make check"), ("", "npm test | tee log")]
)
def test_the_hook_stays_silent_for_an_allowed_form_or_the_main_session(agent_type: str, command: str) -> None:
    done = _call(agent_type, command)
    assert (done.returncode, done.stdout) == (0, "")


def test_the_hook_blocks_on_input_that_is_not_json() -> None:
    done = subprocess.run(
        [sys.executable, str(HOOK)], input="x", capture_output=True, text=True, timeout=10, check=False
    )
    assert done.returncode == 2
    assert "unreadable-input" in done.stderr


def test_the_hook_is_registered_for_each_bash_call() -> None:
    hooks = json.loads(HOOK.parents[1].joinpath("hooks/hooks.json").read_text(encoding="utf-8"))["hooks"]
    commands = [h["command"] for e in hooks["PreToolUse"] if e["matcher"] == "Bash" for h in e["hooks"]]
    assert commands == ['python3 "${CLAUDE_PLUGIN_ROOT}/scripts/regcheck_bash_guard.py"']


def test_the_copy_of_the_hook_edge_holds_the_bash_form_rule() -> None:
    assert hook_io.bash_form_problem("make check") is None
    assert hook_io.bash_form_problem("make check; id") == "shell syntax ';'"
