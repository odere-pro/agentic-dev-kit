from __future__ import annotations

import sys

if sys.version_info < (3, 11):  # noqa: UP036
    sys.stderr.write("team_bash_guard: python-too-old: python3 is older than 3.11. Put Python 3.11+ first on PATH.\n")
    sys.exit(1)

from collections.abc import Mapping

from hook_io import OnFailure, Outcome, guard_bash, run

HOOK = "team_bash_guard"
EVENT = "PreToolUse"
ON_FAILURE: OnFailure = "block"
PLUGIN = "team-build"
RESTRICTED_AGENTS = frozenset(
    {"collector", "developer", "document-author", "orchestrator", "privacy-officer", "qa", "worker"}
)
HINT = "Run a project command as <task commands> run '<command>', with the task commands of the prompt."


def answer(raw: str, env: Mapping[str, str]) -> Outcome:
    return guard_bash(raw, PLUGIN, RESTRICTED_AGENTS, HINT)


if __name__ == "__main__":
    sys.exit(run(HOOK, EVENT, answer, ON_FAILURE))
