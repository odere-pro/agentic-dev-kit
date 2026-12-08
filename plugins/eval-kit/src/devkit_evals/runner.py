"""Run an app's eval set: an injected async task per case, `runs` times, scored by an app scorer.

The model and baseline tasks see the same cases in id order. Thresholds apply to the model task.
`run_eval` refuses to start when the held-out cases changed since `labels freeze`.
"""

from __future__ import annotations

import time
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import datetime
from pathlib import Path
from typing import Literal

from devkit_evals.calls import CallStat, call_rows, calls_name, unwrap, write_calls
from devkit_evals.cases import Case, Threshold, check_frozen, load_cases, load_thresholds
from devkit_evals.metrics import pass_at_k_all, percentile
from devkit_evals.notes import NotesFn, RunFacts, file_digests
from devkit_evals.notes import warm_up as run_warm_up
from devkit_evals.report import render, results_name

Task = Callable[[Case], Awaitable[object]]
Timer = Callable[[], float]
Status = Literal["PASS", "FAIL", "REPORT", "NO DATA"]
RATE_METRIC = "pass_rate"
CONSISTENCY_METRIC = "pass_k"
LATENCY_METRIC = "p95_latency_s"
RESULTS_FILE = "RESULTS.md"


@dataclass(frozen=True)
class Count:
    """Hits out of a total for one metric. ``metric`` only names the count in errors."""

    hits: int
    total: int
    metric: str = field(default="", compare=False)

    def __post_init__(self) -> None:
        label = f"metric {self.metric!r}" if self.metric else "a Count"
        if not all(isinstance(n, int) and not isinstance(n, bool) for n in (self.hits, self.total)):
            raise TypeError(f"{label}: hits and total must be int, got {self.hits!r} of {self.total!r}")
        if not 0 <= self.hits <= self.total:
            raise ValueError(f"{label}: need 0 <= hits <= total, got {self.hits} of {self.total}; check the scorer")


def f1(tp: int, fp: int, fn: int) -> Count:
    """F1 as a Count: 2·TP hits of 2·TP + FP + FN. It is not a proportion of cases."""
    if min(tp, fp, fn) < 0:
        raise ValueError(f"metric 'f1': tp, fp and fn must be >= 0, got {tp}, {fp}, {fn}")
    return Count(2 * tp, 2 * tp + fp + fn, metric="f1")


@dataclass(frozen=True)
class CaseScore:
    """What a scorer returns for one output: pass or fail, each miss in words, and metric counts."""

    passed: bool
    misses: tuple[str, ...] = ()
    counts: Mapping[str, Count] = field(default_factory=dict)


Scorer = Callable[[Case, object], CaseScore]


@dataclass(frozen=True)
class CaseRun:
    case_id: str
    run: int
    passed: bool
    misses: tuple[str, ...]
    counts: Mapping[str, Count]
    latency_s: float
    error: str | None = None
    calls: tuple[CallStat, ...] = ()

    @property
    def answered_by(self) -> str:
        return self.calls[-1].model if self.calls else "-"


@dataclass(frozen=True)
class MetricValue:
    value: float
    hits: int | None = None
    total: int | None = None


@dataclass(frozen=True)
class TaskResult:
    name: str
    case_ids: tuple[str, ...]
    runs: tuple[tuple[CaseRun, ...], ...]
    metrics: Mapping[str, MetricValue]

    @property
    def cases_all_pass(self) -> int:
        return sum(all(run[i].passed for run in self.runs) for i in range(len(self.case_ids)))

    @property
    def errors(self) -> int:
        return sum(r.error is not None for run in self.runs for r in run)


@dataclass(frozen=True)
class Verdict:
    metric: str
    threshold: Threshold
    value: MetricValue | None
    status: Status


@dataclass(frozen=True)
class SplitResult:
    """Model and baseline results for one split, with their verdicts."""

    model: TaskResult
    baseline: TaskResult | None
    verdicts: tuple[Verdict, ...]


@dataclass(frozen=True)
class RunInfo:
    app: str
    date: datetime
    model: str
    route: str
    prompt_version: str
    command: str
    runs: int
    chain: int | None = None
    models: tuple[str, ...] = ()


@dataclass(frozen=True)
class EvalReport:
    info: RunInfo
    model: TaskResult
    baseline: TaskResult | None
    verdicts: tuple[Verdict, ...]
    results_file: str = RESULTS_FILE
    splits: Mapping[str, SplitResult] = field(default_factory=dict)
    facts: RunFacts = field(default_factory=RunFacts)
    app_notes: tuple[str, ...] = ()

    @property
    def passed(self) -> bool:
        return all(v.status in {"PASS", "REPORT"} for v in self.verdicts)


def exact_match(case: Case, output: object) -> CaseScore:
    """Default scorer: each expected element must equal the same key in a mapping output."""
    got = output if isinstance(output, Mapping) else {}
    misses = tuple(
        f"{key}: expected {value!r}, got {got.get(key)!r}"
        for key, value in sorted(case.expected.items())
        if got.get(key) != value
    )
    total = len(case.expected)
    return CaseScore(passed=not misses, misses=misses, counts={"elements": Count(total - len(misses), total)})


async def _one(task: Task, scorer: Scorer, case: Case, run: int, timer: Timer) -> CaseRun:
    start = timer()
    try:
        output, calls = unwrap(await task(case))
    except Exception as exc:  # noqa: BLE001
        error = type(exc).__name__
        return CaseRun(case.id, run, False, (f"task error: {error}",), {}, timer() - start, error)
    latency = timer() - start
    score = scorer(case, output)
    return CaseRun(case.id, run, score.passed, score.misses, dict(score.counts), latency, calls=calls)


def _metrics(runs: Sequence[Sequence[CaseRun]]) -> dict[str, MetricValue]:
    flat = [r for run in runs for r in run]
    hits = sum(r.passed for r in flat)
    out = {
        RATE_METRIC: MetricValue(hits / len(flat), hits, len(flat)),
        CONSISTENCY_METRIC: MetricValue(pass_at_k_all([[r.passed for r in run] for run in runs], len(runs))),
        LATENCY_METRIC: MetricValue(percentile([r.latency_s for r in flat], 0.95)),
    }
    for name in sorted({n for r in flat for n in r.counts}):
        h = sum(r.counts[name].hits for r in flat if name in r.counts)
        t = sum(r.counts[name].total for r in flat if name in r.counts)
        out[name] = MetricValue(h / t if t else 0.0, h, t)
    return out


async def run_task(
    name: str, task: Task, scorer: Scorer, cases: Sequence[Case], runs: int, timer: Timer = time.perf_counter
) -> TaskResult:
    """Run every case `runs` times in id order, one call at a time, so results do not depend on timing."""
    if runs < 1:
        raise ValueError(f"runs must be 1 or more, not {runs}")
    ordered = sorted(cases, key=lambda c: c.id)
    collected: list[tuple[CaseRun, ...]] = []
    for run in range(1, runs + 1):
        collected.append(tuple([await _one(task, scorer, case, run, timer) for case in ordered]))
    all_runs = tuple(collected)
    return TaskResult(name, tuple(c.id for c in ordered), all_runs, _metrics(all_runs))


def _status(bar: Threshold, value: MetricValue | None) -> Status:
    if bar.report:
        return "REPORT"
    if value is None:
        return "NO DATA"
    if bar.min is not None:
        return "PASS" if value.value >= bar.min else "FAIL"
    return "PASS" if bar.max is not None and value.value <= bar.max else "FAIL"


def judge(metrics: Mapping[str, MetricValue], thresholds: Mapping[str, Threshold]) -> tuple[Verdict, ...]:
    return tuple(
        Verdict(m, thresholds[m], metrics.get(m), _status(thresholds[m], metrics.get(m))) for m in sorted(thresholds)
    )


def _restrict(result: TaskResult, ids: frozenset[str]) -> TaskResult:
    keep = [i for i, case_id in enumerate(result.case_ids) if case_id in ids]
    runs = tuple(tuple(run[i] for i in keep) for run in result.runs)
    return TaskResult(result.name, tuple(result.case_ids[i] for i in keep), runs, _metrics(runs))


def _applies(verdict: Verdict) -> bool:
    return verdict.value is not None and verdict.value.total != 0


def split_results(
    model: TaskResult, baseline: TaskResult | None, cases: Sequence[Case], thresholds: Mapping[str, Threshold]
) -> dict[str, SplitResult]:
    """One result per non-empty split (`dev`, `test`). A metric with no cases in a split has no row there."""
    found: dict[str, SplitResult] = {}
    for split in ("dev", "test"):
        ids = frozenset(c.id for c in cases if c.split == split)
        if not ids:
            continue
        part = _restrict(model, ids)
        verdicts = tuple(v for v in judge(part.metrics, thresholds) if _applies(v))
        found[split] = SplitResult(part, None if baseline is None else _restrict(baseline, ids), verdicts)
    return found


@dataclass(frozen=True)
class EvalPlan:
    """Everything one eval run needs; each app injects its tasks and scorer."""

    eval_dir: Path
    info: RunInfo
    task: Task
    scorer: Scorer = exact_match
    baseline: Task | None = None
    timer: Timer = time.perf_counter
    notes: NotesFn | None = None
    warm_up: bool = False


def is_sample_run(cases: Sequence[Case]) -> bool:
    """A run whose cases are all `sample: true` proves the pipeline only and must not look like a result."""
    return bool(cases) and all(c.sample for c in cases)


async def _warm_up_facts(plan: EvalPlan, cases: Sequence[Case], before: Mapping[str, str]) -> RunFacts:
    if not plan.warm_up or not cases:
        return RunFacts(files_before=before)
    seconds, error = await run_warm_up(plan.task, cases[0], plan.timer)
    return RunFacts(seconds, error, before)


async def run_eval(plan: EvalPlan) -> EvalReport:
    """Check the freeze, warm up, run model and baseline, judge thresholds, write the results and call files.

    File names come from `results_name` and `calls_name`: sample runs and chain runs get their own files.
    """
    case_file, thresholds = load_cases(plan.eval_dir), load_thresholds(plan.eval_dir)
    check_frozen(plan.eval_dir, case_file.cases)
    facts = await _warm_up_facts(plan, case_file.cases, file_digests(plan.eval_dir))
    model = await run_task("model", plan.task, plan.scorer, case_file.cases, plan.info.runs, plan.timer)
    base = plan.baseline
    baseline = (
        await run_task("baseline", base, plan.scorer, case_file.cases, plan.info.runs, plan.timer) if base else None
    )
    sample, chain = is_sample_run(case_file.cases), plan.info.chain
    results_file = results_name(sample, chain)
    report = EvalReport(
        plan.info,
        model,
        baseline,
        judge(model.metrics, thresholds.metrics),
        results_file,
        split_results(model, baseline, case_file.cases, thresholds.metrics),
        replace(facts, files_after=file_digests(plan.eval_dir)),
    )
    if plan.notes is not None:
        report = replace(report, app_notes=tuple(plan.notes(report, case_file.cases)))
    (plan.eval_dir / results_file).write_text(render(report, case_file.cases), encoding="utf-8")
    write_calls(plan.eval_dir / calls_name(sample, chain), call_rows([t for t in (model, baseline) if t]))
    return report
