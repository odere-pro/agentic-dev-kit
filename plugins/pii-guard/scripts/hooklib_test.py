from __future__ import annotations

import importlib.util
import io
import json
import sys
from pathlib import Path
from types import ModuleType

import pytest

pytestmark = pytest.mark.req("SO-07")


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("pii_guard_hooklib", Path(__file__).resolve().parent / "hooklib.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


hooklib = _load()


def test_read_event_reads_one_json_object_or_nothing() -> None:
    assert hooklib.read_event(io.StringIO('{"tool_name": "Read"}')) == {"tool_name": "Read"}
    assert hooklib.read_event(io.StringIO("  ")) == {}
    with pytest.raises(ValueError, match="not a JSON object"):
        hooklib.read_event(io.StringIO("[1]"))


def test_deny_and_block_write_the_hook_answer_shapes() -> None:
    denied = json.loads(hooklib.deny("pnr"))["hookSpecificOutput"]
    assert denied == {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "pnr"}
    assert json.loads(hooklib.block("email")) == {"decision": "block", "reason": "email"}
    assert hooklib.say(["pnr", "email"]) == "pnr, email"


def test_the_project_root_and_policy_come_from_the_session_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(tmp_path))
    assert hooklib.project_root() == tmp_path.resolve()
    assert type(hooklib.policy()).__name__ == "Policy"
    assert str(hooklib.PLUGIN_SRC) in sys.path


def test_an_old_python_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(hooklib, "MIN_PYTHON", (99, 0))
    with pytest.raises(RuntimeError, match=r"needs Python 99\.0"):
        hooklib.project_root()
