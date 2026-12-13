from __future__ import annotations

import re
from collections.abc import Sequence

MAX_ROUNDS = 2
ID = re.compile(r"^- ([^\s:]+)")


def blocked_ids(text: str) -> frozenset[str]:
    return frozenset(m.group(1) for line in text.splitlines() if (m := ID.match(line)))


def entry(task_id: str, codes: Sequence[int], reason: str) -> str:
    listed = ", ".join(str(c) for c in codes)
    return (
        f"- {task_id}: blocked after {MAX_ROUNDS} fix rounds. Exit codes: {listed}. Reason: {' '.join(reason.split())}"
    )


def appended(text: str, line: str) -> str:
    base = text if text == "" or text.endswith("\n") else f"{text}\n"
    return f"{base}{line}\n"
