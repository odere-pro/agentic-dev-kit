"""Run a hook the way Claude Code does, and write its tests as cases that read as a spec.

Each `Case` names the behaviour in plain words, starting with the verb of its result. Use the name as the
pytest id, so `pytest -v` prints one spec line for each case. `run_hook` runs the hook as its own process, in an
empty folder, with an empty PATH and only the variables of the case. Spec: `hook_cases_test.py`.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

RUN_SECONDS = 10
ROOT = "{root}"
GIT_INIT = (("git", "init", "-q"),)
GIT_COMMIT = (
    ("git", "add", "-A"),
    ("git", "-c", "user.name=test", "-c", "user.email=test", "commit", "-q", "-m", "x"),
)


def venv_link(name: str) -> dict[str, str]:
    """A link `.venv/bin/<name>` to the tool of the test environment, for a case that needs the project tool."""
    local = Path(sys.prefix) / "bin" / name
    return {f".venv/bin/{name}": str(local if local.is_file() else shutil.which(name) or local)}


def path_with(name: str) -> dict[str, str]:
    """A PATH that holds only the folder of one tool, such as git."""
    return {"PATH": str(Path(shutil.which(name) or f"/usr/bin/{name}").parent)}


@dataclass(frozen=True)
class Result:
    exit_code: int
    stdout: Any = None
    stderr: str = ""
    verb: str = field(default="", compare=False)
    files: Mapping[str, str] = field(default_factory=dict, compare=False)


def stays_silent() -> Result:
    return Result(0, verb="stays silent")


def _permission(decision: str, reason: str) -> dict[str, Any]:
    specific = {"hookEventName": "PreToolUse", "permissionDecision": decision}
    if reason:
        specific["permissionDecisionReason"] = reason
    return {"hookSpecificOutput": specific}


def denies(reason: str) -> Result:
    return Result(0, _permission("deny", reason), verb="denies")


def asks(reason: str) -> Result:
    return Result(0, _permission("ask", reason), verb="asks")


def allows(reason: str = "") -> Result:
    return Result(0, _permission("allow", reason), verb="allows")


def blocks(reason: str) -> Result:
    return Result(0, {"decision": "block", "reason": reason}, verb="blocks")


def warns(notice: str) -> Result:
    return Result(0, {"systemMessage": notice}, verb="warns")


def fails(stderr: str, exit_code: int = 1) -> Result:
    return Result(exit_code, None, stderr, verb="fails")


def tool_call(tool: str, event: str = "PreToolUse", **tool_input: Any) -> dict[str, Any]:
    return {"session_id": "test", "hook_event_name": event, "tool_name": tool, "tool_input": tool_input}


def write_call(file_path: str, content: str = "x", event: str = "PreToolUse") -> dict[str, Any]:
    return tool_call("Write", event, file_path=file_path, content=content)


def edit_call(file_path: str, new_string: str = "b", event: str = "PreToolUse") -> dict[str, Any]:
    return tool_call("Edit", event, file_path=file_path, old_string="a", new_string=new_string)


def bash_call(command: str, event: str = "PreToolUse") -> dict[str, Any]:
    return tool_call("Bash", event, command=command, description="test")


def stop_event(active: bool = False, cwd: str = ROOT) -> dict[str, Any]:
    return {"session_id": "test", "hook_event_name": "Stop", "stop_hook_active": active, "cwd": cwd}


@dataclass(frozen=True)
class Case:
    """One behaviour: the event given, the files and links in the folder, and the result."""

    name: str
    given: Mapping[str, Any] | str
    then: Result
    env: Mapping[str, str] = field(default_factory=dict)
    files: Mapping[str, str] = field(default_factory=dict)
    links: Mapping[str, str] = field(default_factory=dict)
    setup: tuple[tuple[str, ...], ...] = ()
    after: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.name.startswith(self.then.verb):
            raise ValueError(f"case '{self.name}' must start with '{self.then.verb}'")


def _setup(root: Path, commands: tuple[tuple[str, ...], ...]) -> None:
    """Run each command once in the folder of the case, before the hook. Git reads no user or system settings."""
    git_env = {**os.environ, "HOME": str(root), "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}
    for argv in commands:
        subprocess.run(argv, cwd=root, env=git_env, capture_output=True, check=True, timeout=RUN_SECONDS)


def _prepare(root: Path, case: Case) -> str:
    for name, text in case.files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text, encoding="utf-8")
    for name, target in case.links.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).symlink_to(target)
    _setup(root, case.setup)
    given = case.given if isinstance(case.given, str) else json.dumps(case.given)
    return given.replace(ROOT, str(root))


def run_hook(hook: Path, case: Case) -> Result:
    """Run the hook as its own process. ``{root}`` in the event, the env and the output is the case folder."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        stdin = _prepare(root, case)
        (root / ".empty-path").mkdir()
        extra = {key: value.replace(ROOT, str(root)) for key, value in case.env.items()}
        env = {"PATH": str(root / ".empty-path"), "HOME": str(root), **extra}
        done = subprocess.run(
            [sys.executable, str(hook)],
            input=stdin.encode("utf-8", errors="surrogateescape"),
            capture_output=True,
            cwd=root,
            env=env,
            timeout=RUN_SECONDS,
            check=False,
        )
        out, err = (text.decode("utf-8").replace(str(root), ROOT) for text in (done.stdout, done.stderr))
        files = {name: (root / name).read_text(encoding="utf-8") for name in case.after}
    return Result(done.returncode, json.loads(out) if out else None, err, files=files)


def check(hook: Path, case: Case) -> Result:
    """Run the case. Raise AssertionError when the result or the files differ, else return the result."""
    result = run_hook(hook, case)
    if result != case.then or result.files != dict(case.after):
        raise AssertionError(f"{case.name}\n got: {result}\nwant: {case.then} files {dict(case.after)}")
    return result
