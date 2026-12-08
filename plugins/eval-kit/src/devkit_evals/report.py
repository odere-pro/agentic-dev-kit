"""Render an eval report: run facts, label agreement, counts with Wilson intervals, every miss, verdicts.

A real run lands in `eval/RESULTS.md`, a sample-only run in `eval/RESULTS.sample.md`.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

from devkit_evals.labels import label_agreement
from devkit_evals.metrics import wilson
from devkit_evals.notes import render_notes

if TYPE_CHECKING:
    from devkit_evals.cases import Case, Threshold
    from devkit_evals.runner import EvalReport, MetricValue, TaskResult, Verdict


def results_name(sample: bool, chain: int | None) -> str:
    """`RESULTS.md` for a model run, `RESULTS.chain-<n>.md` for a chain run; a sample run adds `sample`."""
    stem = "RESULTS.sample" if sample else "RESULTS"
    return f"{stem}.md" if chain is None else f"{stem}.chain-{chain}.md"


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def _count(hits: int, total: int) -> str:
    low, high = wilson(hits, total)
    return f"{hits} of {total} (95% CI {low:.2f}-{high:.2f})"


def _value(value: MetricValue | None) -> str:
    if value is None:
        return "no data"
    if value.hits is None or value.total is None:
        return f"{value.value:.3f}"
    return f"{value.value:.3f} = {_count(value.hits, value.total)}"


def _bar(threshold: Threshold) -> str:
    if threshold.min is not None:
        return f">= {threshold.min:g}"
    if threshold.max is not None:
        return f"<= {threshold.max:g}"
    return "report"


def _header(report: EvalReport, cases: Sequence[Case]) -> list[str]:
    info = report.info
    held_out = sum(c.split == "test" for c in cases)
    samples = sum(c.sample for c in cases)
    lines = [
        f"# Eval results: {info.app}",
        "",
        f"- Date: {info.date.isoformat(timespec='seconds')}",
        f"- Model: {info.model}",
        f"- Route: {info.route}",
        f"- Prompt version: {info.prompt_version}",
        f"- Command: `{info.command}`",
        "- Intervals: 95% Wilson score interval (CI).",
        f"- Cases: {len(cases)} ({held_out} held-out test, {len(cases) - held_out} dev), {info.runs} runs each",
        f"- Overall: {'PASS' if report.passed else 'FAIL'}",
    ]
    if info.chain is not None:
        lines.insert(4, f"- Chain: {info.chain} ({', '.join(info.models)})")
    if samples:
        lines.append(f"- Sample cases: {samples}. These prove the pipeline only. They are not a result.")
    return lines


def _summary(result: TaskResult) -> list[str]:
    runs = len(result.runs)
    n = len(result.case_ids)
    return [
        f"- Cases that pass in all {runs} runs: {_count(result.cases_all_pass, n)}",
        f"- pass^{runs}: {result.metrics['pass_k'].value:.3f}",
        f"- Task errors: {result.errors} of {n * runs} calls",
    ]


def _verdicts(verdicts: Sequence[Verdict]) -> list[str]:
    lines = ["| Metric | Req | Target | Value | Status |", "|---|---|---|---|---|"]
    for v in verdicts:
        reqs = ", ".join(v.threshold.req_ids)
        lines.append(f"| {v.metric} | {reqs} | {_bar(v.threshold)} | {_value(v.value)} | {v.status} |")
    return lines


def _comparison(model_result: TaskResult, baseline: TaskResult | None) -> list[str]:
    if baseline is None:
        return ["No baseline task was given."]
    names = sorted(set(model_result.metrics) | set(baseline.metrics))
    lines = ["| Metric | Baseline | Model |", "|---|---|---|"]
    for name in names:
        base, model = baseline.metrics.get(name), model_result.metrics.get(name)
        lines.append(f"| {name} | {_value(base)} | {_value(model)} |")
    return lines


def _misses(result: TaskResult, held_out: set[str]) -> list[str]:
    named = any(r.calls for run in result.runs for r in run)
    rows = [
        f"| {r.case_id} | {'test' if r.case_id in held_out else 'dev'} | {r.run} | "
        f"{r.answered_by + ' | ' if named else ''}{_cell(miss)} |"
        for i in range(len(result.case_ids))
        for run in result.runs
        for r in (run[i],)
        if not r.passed
        for miss in (r.misses or ("failed, no detail from scorer",))
    ]
    if not rows:
        return ["No misses."]
    if named:
        return ["| Case | Split | Run | Model | Miss |", "|---|---|---|---|---|", *rows]
    return ["| Case | Split | Run | Miss |", "|---|---|---|---|", *rows]


def _agreement(cases: Sequence[Case]) -> list[str]:
    found = label_agreement(cases)
    if found is None:
        return ["No second label set; kappa not computed."]
    return [
        f"- Cohen's kappa, owner vs second labeller: {found.kappa:.3f}",
        f"- n: {found.elements} elements in {found.cases} cases",
    ]


def _by_split(report: EvalReport) -> list[str]:
    if len(report.splits) < 2:
        return []
    lines: list[str] = []
    for name, part in report.splits.items():
        lines += ["", f"## Split: {name} ({len(part.model.case_ids)} cases)", "", *_summary(part.model), ""]
        lines += [*_verdicts(part.verdicts), "", *_comparison(part.model, part.baseline)]
    return lines


def render(report: EvalReport, cases: Sequence[Case]) -> str:
    held_out = {c.id for c in cases if c.split == "test"}
    parts = [
        *_header(report, cases),
        "",
        "## Label agreement",
        "",
        *_agreement(cases),
        "",
        "## Run notes",
        "",
        *render_notes(report),
        "",
        "## Model",
        "",
        *_summary(report.model),
        "",
        "## Thresholds",
        "",
        *_verdicts(report.verdicts),
        "",
        "## Baseline and model",
        "",
        *_comparison(report.model, report.baseline),
        *_by_split(report),
        "",
        "## Misses: model",
        "",
        *_misses(report.model, held_out),
    ]
    if report.baseline is not None:
        parts += ["", "## Misses: baseline", "", *_misses(report.baseline, held_out)]
    return "\n".join(parts) + "\n"
