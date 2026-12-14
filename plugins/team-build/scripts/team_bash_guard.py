from __future__ import annotations

import sys

if sys.version_info < (3, 11):  # noqa: UP036
    sys.stderr.write("team_bash_guard: python-too-old: python3 is older than 3.11. Put Python 3.11+ first on PATH.\n")
    sys.exit(1)

import shlex
from collections.abc import Mapping

from hook_io import SAFE_SETTINGS, SILENT, OnFailure, Outcome, bash_form_problem, deny, guard_bash, read_event, run

HOOK = "team_bash_guard"
EVENT = "PreToolUse"
ON_FAILURE: OnFailure = "block"
PLUGIN = "team-build"
RESTRICTED_AGENTS = frozenset(
    {
        "collector",
        "designer",
        "developer",
        "document-author",
        "engineering-manager",
        "orchestrator",
        "privacy-officer",
        "product-manager",
        "qa",
        "worker",
    }
)
CONTEXT_AGENTS = frozenset({"designer", "engineering-manager", "product-manager"})
CONTEXT_READS = frozenset({"check", "find", "for", "tags", "validate"})
CONTEXT_STARTS = (
    ("python3", "-m", "devkit_context"),
    ("uv", "run", "python", "-m", "devkit_context"),
    ("uv", "run", "python3", "-m", "devkit_context"),
)
HINT = "Run a project command as <task commands> run '<command>', with the task commands of the prompt."
CONTEXT_TEXT = (
    "runs only the read commands of devkit_context: python3 -m devkit_context with find, for, validate, tags or check."
)


def _command_name(words: list[str]) -> str:
    index = 0
    while index < len(words):
        word = words[index]
        if word == "--root":
            index += 2
        elif word == "--json" or word.startswith("--root="):
            index += 1
        else:
            return word
    return ""


def context_problem(command: str) -> str | None:
    problem = bash_form_problem(command)
    if problem:
        return problem
    words = shlex.split(command)
    while words and "=" in words[0] and words[0].partition("=")[0] in SAFE_SETTINGS:
        words = words[1:]
    start = next((s for s in CONTEXT_STARTS if tuple(words[: len(s)]) == s), None)
    if start is None:
        return "a command that is not devkit_context"
    name = _command_name(words[len(start) :])
    return None if name in CONTEXT_READS else f"the devkit_context command {name!r}"


def context_answer(raw: str) -> Outcome:
    event = read_event(raw)
    prefix, _, name = event.text("agent_type").rpartition(":")
    if event.text("tool_name") != "Bash" or prefix not in ("", PLUGIN) or name not in CONTEXT_AGENTS:
        return SILENT
    problem = context_problem(event.text("tool_input", "command"))
    return deny(f"{name} {CONTEXT_TEXT} Found: {problem}") if problem else SILENT


def answer(raw: str, env: Mapping[str, str]) -> Outcome:
    outcome = guard_bash(raw, PLUGIN, RESTRICTED_AGENTS - CONTEXT_AGENTS, HINT)
    return outcome if outcome != SILENT else context_answer(raw)


if __name__ == "__main__":
    sys.exit(run(HOOK, EVENT, answer, ON_FAILURE))
