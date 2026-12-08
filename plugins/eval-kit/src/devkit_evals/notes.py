"""Run notes: facts about one eval run that any app shares, and the shape of an app's own note lines.

The generic lines are run size, warm-up time, file hashes before and after the run, and failed thresholds.
An app adds its own lines with a `module:function` of (report, cases) that returns text lines. Notes hold
ids, counts, hashes and timings only. Never case text.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

from devkit_evals.cases import CASES_FILE, DIGEST_FILE, THRESHOLDS_FILE

if TYPE_CHECKING:
    from devkit_evals.cases import Case
    from devkit_evals.runner import EvalReport, Task, Timer

WATCHED_FILES = (DIGEST_FILE, CASES_FILE, THRESHOLDS_FILE)
ABSENT = "absent"
FAILED_STATUSES = frozenset({"FAIL", "NO DATA"})

NotesFn = Callable[["EvalReport", Sequence["Case"]], Sequence[str]]


@dataclass(frozen=True)
class RunFacts:
    """What the runner saw outside the scored calls: the warm-up call and the file hashes S0 and S1."""

    warm_up_s: float | None = None
    warm_up_error: str | None = None
    files_before: Mapping[str, str] = field(default_factory=dict)
    files_after: Mapping[str, str] = field(default_factory=dict)


def file_digests(eval_dir: Path) -> dict[str, str]:
    """SHA-256 of each watched file in the eval folder; `absent` for a missing one."""
    found = {}
    for name in WATCHED_FILES:
        path = eval_dir / name
        found[name] = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else ABSENT
    return found


async def warm_up(task: Task, case: Case, timer: Timer) -> tuple[float | None, str | None]:
    """Run the model task once before the scored runs. Return its seconds, or the error type name."""
    start = timer()
    try:
        await task(case)
    except Exception as exc:  # noqa: BLE001
        return None, type(exc).__name__
    return timer() - start, None


def _warm_up_line(facts: RunFacts) -> list[str]:
    if facts.warm_up_error is not None:
        return [f"Warm-up call: one model call ran before the run and failed ({facts.warm_up_error})."]
    if facts.warm_up_s is None:
        return ["Warm-up call: none ran before the run."]
    return [f"Warm-up call: one model call ran before the run and took {facts.warm_up_s:.1f} s (cold load)."]


def _hash_lines(facts: RunFacts) -> list[str]:
    changed = [n for n in facts.files_after if facts.files_before.get(n) != facts.files_after[n]]
    if not changed:
        pairs = "; ".join(f"{n}: {h}" for n, h in facts.files_after.items())
        return ["Shasum S0 (before the run) and S1 (after the run) are equal.", f"Hashes: {pairs}."]
    return [
        "Shasum S0 (before the run) and S1 (after the run) differ.",
        *(f"{n}: S0 {facts.files_before.get(n, ABSENT)}, S1 {facts.files_after[n]}." for n in changed),
    ]


def generic_notes(report: EvalReport) -> list[str]:
    """The notes every app gets, from run data alone."""
    cases = len(report.model.case_ids)
    runs = report.info.runs
    failed = [v.metric for v in report.verdicts if v.status in FAILED_STATUSES]
    return [
        f"Run size: {cases} cases x {runs} runs = {cases * runs} model calls.",
        *_warm_up_line(report.facts),
        *_hash_lines(report.facts),
        f"Failed thresholds: {', '.join(failed) or 'none'}.",
    ]


def render_notes(report: EvalReport) -> list[str]:
    """The `Run notes` list: generic lines first, then the lines the app gave."""
    return [f"- {line}" for line in (*generic_notes(report), *report.app_notes)]
