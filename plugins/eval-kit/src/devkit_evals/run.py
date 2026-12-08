"""CLI: `python -m devkit_evals.run --app <app> (--chain N | --model REF) --task <module:function> [--models FILE]`.

Exit 0 when every threshold passes, 1 when one fails or has no data, 2 when the eval cannot start.
"""

from __future__ import annotations

import argparse
import asyncio
import importlib
import inspect
import shlex
import sys
import time
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from devkit_evals.cases import Case, EvalError
from devkit_evals.notes import NotesFn
from devkit_evals.runner import EvalPlan, RunInfo, Scorer, Task, Timer, exact_match, run_eval
from devkit_evals.selection import Selection, load_selection

NOT_SET = "not set"


def load_callable(ref: str) -> Callable[..., object]:
    """Import `package.module:function` and return the function."""
    module_name, sep, attr = ref.partition(":")
    if not sep or not module_name or not attr:
        raise EvalError(f"{ref}: use module:function")
    try:
        target = getattr(importlib.import_module(module_name), attr)
    except (ImportError, AttributeError) as exc:
        raise EvalError(f"{ref}: cannot import ({type(exc).__name__})") from exc
    if not callable(target):
        raise EvalError(f"{ref}: not callable")
    return cast(Callable[..., object], target)


def prompt_version(task_ref: str, given: str) -> str:
    """The prompt version from the task module's `PROMPT_VERSION`, so the report names the prompt that ran.

    A typed `--prompt-version` is kept only when the task module has none. A typed label that differs from the
    code stops the eval, because the report would name a prompt that did not run.
    """
    code = getattr(importlib.import_module(task_ref.partition(":")[0]), "PROMPT_VERSION", None)
    if not isinstance(code, str):
        return given
    if given not in (NOT_SET, code):
        raise EvalError(f"--prompt-version {given} differs from PROMPT_VERSION {code} in the task code")
    return code


def bind_selection(task: Callable[..., object], selection: Selection) -> Task:
    """Give a task of `(case, selection)` its selection. A task of `(case)` runs as it is."""
    if len(inspect.signature(task).parameters) < 2:
        return cast(Task, task)

    async def bound(case: Case) -> object:
        return await cast(Awaitable[object], task(case, selection))

    return bound


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="python -m devkit_evals.run", description=__doc__)
    ap.add_argument("--app", required=True)
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--task", required=True, help="module:function, an async function of one Case")
    ap.add_argument("--baseline", help="module:function, the rules-only or keyword task")
    ap.add_argument("--scorer", help="module:function returning CaseScore; default exact_match")
    ap.add_argument("--notes", help="module:function of (report, cases) returning the app's run note lines")
    ap.add_argument("--warm-up", action="store_true", help="run one model call before the scored runs and time it")
    ap.add_argument("--chain", type=int, help="chain number, from 1, in --models")
    ap.add_argument("--pair", type=int, help="the same option as --chain")
    ap.add_argument("--model", help="a model reference; give this or --chain")
    ap.add_argument("--models", type=Path, help="the models.yaml file with routes, models and chains")
    ap.add_argument("--route", default=NOT_SET)
    ap.add_argument("--prompt-version", default=NOT_SET, help="only when the task module has no PROMPT_VERSION")
    ap.add_argument("--command", help="entry point line to record in the report; default: this python call")
    ap.add_argument("--root", type=Path, default=Path.cwd())
    return ap


def build_plan(
    args: argparse.Namespace, argv: list[str], now: datetime, timer: Timer, selection: Selection
) -> EvalPlan:
    task = bind_selection(load_callable(args.task), selection)
    info = RunInfo(
        app=args.app,
        date=now,
        model=selection.refs[0],
        route=args.route,
        prompt_version=prompt_version(args.task, args.prompt_version),
        command=args.command or shlex.join(["python", "-m", "devkit_evals.run", *argv]),
        runs=args.runs,
        chain=selection.chain,
        models=selection.refs,
    )
    return EvalPlan(
        eval_dir=args.root / args.app / "eval",
        info=info,
        task=task,
        scorer=cast(Scorer, load_callable(args.scorer)) if args.scorer else exact_match,
        baseline=bind_selection(load_callable(args.baseline), selection) if args.baseline else None,
        timer=timer,
        notes=cast(NotesFn, load_callable(args.notes)) if args.notes else None,
        warm_up=args.warm_up,
    )


def main(argv: list[str] | None = None, now: datetime | None = None, timer: Timer = time.perf_counter) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    args = _parser().parse_args(raw)
    try:
        if args.runs < 1:
            raise EvalError(f"--runs must be 1 or more, not {args.runs}")
        if args.chain is not None and args.pair is not None:
            raise EvalError("give --chain or --pair, not both")
        chain = args.chain if args.chain is not None else args.pair
        selection = load_selection(args.models, chain, args.model)
        report = asyncio.run(run_eval(build_plan(args, raw, now or datetime.now(UTC), timer, selection)))
    except EvalError as exc:
        print(f"eval: {exc}", file=sys.stderr)
        return 2
    failed = [v.metric for v in report.verdicts if v.status in {"FAIL", "NO DATA"}]
    model = report.model
    print(f"eval: {args.app}: {model.cases_all_pass} of {len(model.case_ids)} cases pass in all {args.runs} runs")
    written = args.root / args.app / "eval" / report.results_file
    print(f"eval: wrote {written}; failed thresholds: {', '.join(failed) or 'none'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
