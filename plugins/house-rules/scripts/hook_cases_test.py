"""Spec of the case runner: it runs a hook as Claude Code does and compares the whole result."""

from __future__ import annotations

from pathlib import Path

import pytest

import hook_cases as hc

pytestmark = pytest.mark.req("HR-HOOK-IO")

SAMPLE = """
import json, os, pathlib, sys
event = json.load(sys.stdin)
mode = event.get("mode")
if mode == "block":
    print(json.dumps({"decision": "block", "reason": "seen " + event["cwd"]}))
elif mode == "fail":
    sys.stderr.write("broken in " + os.getcwd() + "\\n")
    sys.exit(2)
elif mode == "env":
    print(json.dumps({"systemMessage": os.environ["PATH"] + " " + os.environ.get("EXTRA", "")}))
elif mode == "write":
    pathlib.Path("out.txt").write_text(pathlib.Path("in.txt").read_text() + "!")
elif mode == "git":
    print(json.dumps({"systemMessage": str(pathlib.Path(".git").is_dir())}))
"""


@pytest.fixture
def hook(tmp_path: Path) -> Path:
    path = tmp_path / "sample_hook.py"
    path.write_text(SAMPLE, encoding="utf-8")
    return path


CASES = [
    hc.Case("stays silent when the hook prints nothing", {"mode": "none"}, hc.stays_silent()),
    hc.Case(
        "blocks with the case folder written as {root}", {"mode": "block", "cwd": hc.ROOT}, hc.blocks("seen {root}")
    ),
    hc.Case("fails with the exit code and stderr of the hook", {"mode": "fail"}, hc.fails("broken in {root}\n", 2)),
    hc.Case(
        "warns with an empty PATH and only the variables of the case",
        {"mode": "env"},
        hc.warns("{root}/.empty-path {root}/x"),
        env={"EXTRA": "{root}/x"},
    ),
    hc.Case(
        "stays silent and leaves the files that the case names",
        {"mode": "write"},
        hc.stays_silent(),
        files={"in.txt": "a"},
        after={"out.txt": "a!"},
    ),
    hc.Case("warns after the setup commands ran", {"mode": "git"}, hc.warns("True"), setup=hc.GIT_INIT),
]


@pytest.mark.parametrize("case", CASES, ids=[c.name for c in CASES])
def test_case(hook: Path, case: hc.Case) -> None:
    assert hc.check(hook, case) == case.then


def test_a_case_whose_name_does_not_start_with_its_verb_is_refused() -> None:
    with pytest.raises(ValueError, match="must start with 'blocks'"):
        hc.Case("stops the turn", {}, hc.blocks("x"))


def test_check_fails_when_the_result_differs(hook: Path) -> None:
    with pytest.raises(AssertionError, match="stays silent"):
        assert hc.check(hook, hc.Case("stays silent but it blocks", {"mode": "block", "cwd": "x"}, hc.stays_silent()))


def test_event_builders_give_the_shapes_of_claude_code() -> None:
    assert hc.edit_call("a.py", event="PostToolUse")["tool_input"]["file_path"] == "a.py"
    assert hc.write_call("a.py")["hook_event_name"] == "PreToolUse"
    assert hc.bash_call("ls")["tool_input"]["command"] == "ls"
    assert hc.stop_event(active=True)["stop_hook_active"] is True
