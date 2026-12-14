from __future__ import annotations

import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import traceback
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

Verdict = Literal["allow", "ask", "deny", "block"]
OnFailure = Literal["block", "continue"]
PERMISSION_VERDICTS = ("allow", "ask", "deny")
EXIT_CODE: dict[OnFailure, int] = {"block": 2, "continue": 1}
DEBUG_ENV = "HOOK_DEBUG"
GIT_SAFE = ("-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null")
MAX_TEXT = 9_000
MAX_MESSAGE = 500
CUT = "\n... (cut)"
REPORT = "Report it to the hook's owner"
INTERNAL_FIX = f"{REPORT}; with {DEBUG_ENV}=1 the hook keeps the traceback"
SHELL_CHARS = frozenset("|&;<>()`$\n")
DOUBLE_QUOTE_CHARS = frozenset("`$")
SAFE_STARTS = (
    ("python3",),
    ("uv", "run", "python"),
    ("make",),
    *(("git", read) for read in ("status", "diff", "log", "show")),
)
SAFE_SETTINGS = frozenset({"PYTHONPATH"})
SAFE_TEXT = (
    "may run only python3, PYTHONPATH=<path> python3, uv run python, make or git status, diff, log or show, "
    "as one command with no shell syntax."
)


class HookError(Exception):
    def __init__(self, code: str, detail: str, fix: str = REPORT) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.fix = fix


@dataclass(frozen=True)
class Outcome:
    verdict: Verdict | None = None
    reason: str = ""
    context: str = ""
    notice: str = ""


SILENT = Outcome()


def allow(reason: str = "") -> Outcome:
    return Outcome("allow", reason)


def ask(reason: str) -> Outcome:
    return Outcome("ask", reason)


def deny(reason: str) -> Outcome:
    return Outcome("deny", reason)


def block(reason: str) -> Outcome:
    return Outcome("block", reason)


def inform(context: str) -> Outcome:
    return Outcome(context=context)


def warn(notice: str) -> Outcome:
    return Outcome(notice=notice)


@dataclass(frozen=True)
class Event:
    data: Mapping[str, Any]

    def get(self, *keys: str) -> Any:
        value: Any = self.data
        for key in keys:
            value = value.get(key) if isinstance(value, Mapping) else None
        return value

    def text(self, *keys: str) -> str:
        value = self.get(*keys)
        return value if isinstance(value, str) else ""


def read_event(raw: str) -> Event:
    try:
        data = json.loads(raw)
    except ValueError as error:
        raise HookError("unreadable-input", "stdin is not JSON") from error
    if not isinstance(data, dict):
        raise HookError("unreadable-input", "stdin is not a JSON object")
    return Event(data)


def project_root(cwd: str, env: Mapping[str, str]) -> Path | None:
    raw = env.get("CLAUDE_PROJECT_DIR", "")
    if not raw:
        return None
    root = Path(raw)
    try:
        inside = Path(cwd or root).resolve().is_relative_to(root.resolve())
        return root if inside and root.is_absolute() and root.is_dir() else None
    except (OSError, RuntimeError, ValueError):
        return None


def venv_tool(name: str, root: Path) -> Path | None:
    local = root / ".venv" / "bin" / name
    return local if local.is_file() and os.access(local, os.X_OK) else None


def path_tool(name: str, root: Path) -> Path | None:
    found = Path(shutil.which(name) or "")
    return found if found.is_absolute() and not found.is_relative_to(root) else None


def git_argv(git: Path, *args: str) -> list[str]:
    return [str(git), *GIT_SAFE, *args]


def run_tool(argv: Sequence[str], cwd: Path, seconds: int) -> subprocess.CompletedProcess[str]:
    name = Path(argv[0]).name
    try:
        return subprocess.run(
            argv, cwd=cwd, capture_output=True, text=True, errors="replace", timeout=seconds, check=False
        )
    except (FileNotFoundError, PermissionError) as error:
        raise HookError("tool-missing", f"{name} cannot be started", f"Install {name}") from error
    except subprocess.TimeoutExpired as error:
        raise HookError("tool-timeout", f"{name} ran over {seconds} s", f"Run {name} by hand") from error


def clip(text: str, limit: int = MAX_TEXT) -> str:
    return text if len(text) <= limit else text[: limit - len(CUT)] + CUT


def render(outcome: Outcome, event_name: str) -> str:
    body: dict[str, Any] = {}
    specific: dict[str, Any] = {}
    if outcome.verdict in PERMISSION_VERDICTS:
        if event_name != "PreToolUse":
            raise ValueError(f"{outcome.verdict} is a PreToolUse answer, not {event_name}")
        specific["permissionDecision"] = outcome.verdict
        if outcome.reason:
            specific["permissionDecisionReason"] = clip(outcome.reason)
    elif outcome.verdict == "block":
        body.update(decision="block", reason=clip(outcome.reason))
    if outcome.context:
        specific["additionalContext"] = clip(outcome.context)
    if outcome.notice:
        body["systemMessage"] = clip(outcome.notice)
    if specific:
        body["hookSpecificOutput"] = {"hookEventName": event_name, **specific}
    return json.dumps(body) + "\n" if body else ""


def diagnose(error: Exception) -> HookError:
    if isinstance(error, HookError):
        return error
    frames = traceback.extract_tb(error.__traceback__)
    where = f" at {Path(frames[-1].filename).name}:{frames[-1].lineno}" if frames else ""
    return HookError("internal-error", f"{type(error).__name__}{where}", INTERNAL_FIX)


def keep_traceback(hook: str, caught: Exception) -> str:
    try:
        handle, path = tempfile.mkstemp(prefix=f"{hook}-", suffix=".log")
        with os.fdopen(handle, "w", encoding="utf-8") as log:
            log.write("".join(traceback.format_exception(caught)))
    except OSError as error:
        return f"traceback not written: {type(error).__name__}"
    return f"traceback in {path}"


def failure_line(hook: str, error: HookError) -> str:
    line = f"{hook}: {error.code}: {error.detail}. {error.fix}."
    return " ".join(clip(line, MAX_MESSAGE).split())


def _shell_char(command: str) -> str | None:
    quote, escaped = "", False
    for char in command:
        if escaped or (quote == "'" and char != "'"):
            escaped = False
            continue
        if char == "\\" and quote != "'":
            escaped = True
        elif quote and char == quote:
            quote = ""
        elif quote == '"':
            if char in DOUBLE_QUOTE_CHARS:
                return char
        elif char in "'\"":
            quote = char
        elif char in SHELL_CHARS:
            return char
    return "" if quote else None


def bash_form_problem(command: str) -> str | None:
    found = _shell_char(command)
    if found is not None:
        return f"shell syntax {found!r}" if found else "an open quote"
    words = shlex.split(command)
    start = 0
    while start < len(words) and "=" in words[start]:
        name = words[start].partition("=")[0]
        if name not in SAFE_SETTINGS:
            return f"the setting {name!r}"
        start += 1
    rest = tuple(words[start:])
    if not rest:
        return "no program"
    if any(rest[: len(safe)] == safe for safe in SAFE_STARTS):
        return None
    return f"the program {' '.join(rest[:2]) if rest[0] == 'git' else rest[0]!r}"


def guard_bash(raw: str, plugin: str, agents: frozenset[str], hint: str) -> Outcome:
    event = read_event(raw)
    prefix, _, name = event.text("agent_type").rpartition(":")
    if event.text("tool_name") != "Bash" or prefix not in ("", plugin) or name not in agents:
        return SILENT
    problem = bash_form_problem(event.text("tool_input", "command"))
    return (
        deny(" ".join(part for part in (f"{name} {SAFE_TEXT}", hint, f"Found: {problem}") if part))
        if problem
        else SILENT
    )


Answer = Callable[[str, Mapping[str, str]], Outcome]


def run(hook: str, event_name: str, answer: Answer, on_failure: OnFailure) -> int:
    try:
        raw = sys.stdin.buffer.read().decode("utf-8", errors="surrogateescape")
        out = render(answer(raw, os.environ), event_name)
    except Exception as caught:  # noqa: BLE001
        sys.stderr.write(failure_line(hook, diagnose(caught)) + "\n")
        if os.environ.get(DEBUG_ENV) == "1":
            sys.stderr.write(f"{hook}: {keep_traceback(hook, caught)}\n")
        return EXIT_CODE[on_failure]
    sys.stdout.write(out)
    return 0
