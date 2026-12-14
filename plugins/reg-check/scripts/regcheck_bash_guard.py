from __future__ import annotations

import sys

if sys.version_info < (3, 11):  # noqa: UP036
    sys.stderr.write(
        "regcheck_bash_guard: python-too-old: python3 is older than 3.11. Put Python 3.11+ first on PATH.\n"
    )
    sys.exit(1)

from collections.abc import Mapping

from hook_io import OnFailure, Outcome, guard_bash, run

HOOK = "regcheck_bash_guard"
EVENT = "PreToolUse"
ON_FAILURE: OnFailure = "block"
PLUGIN = "reg-check"
RESTRICTED_AGENTS = frozenset({"compliance-officer"})
HINT = ""


def answer(raw: str, env: Mapping[str, str]) -> Outcome:
    return guard_bash(raw, PLUGIN, RESTRICTED_AGENTS, HINT)


if __name__ == "__main__":
    sys.exit(run(HOOK, EVENT, answer, ON_FAILURE))
