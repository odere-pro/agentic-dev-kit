"""Label checks and the held-out freeze for an app's `eval/cases.yaml`.

`python -m devkit_evals.labels check --app <app>` prints one line per problem and exits 1 on any.
`python -m devkit_evals.labels freeze --app <app>` writes `eval/test.sha256` over the test split.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from devkit_evals.cases import Case, CaseFile, EvalError, load_cases, write_digest
from devkit_evals.metrics import cohen_kappa

ALL_CASES = "all"


def _required_for(case: Case, required: dict[str, tuple[str, ...]]) -> set[str]:
    keys = {ALL_CASES, *case.tags}
    return {element for key in keys for element in required.get(key, ())}


def missing_labels(case_file: CaseFile) -> list[str]:
    problems = []
    for case in case_file.cases:
        missing = sorted(_required_for(case, case_file.required) - case.expected.keys())
        if missing:
            problems.append(f"case {case.id}: no label for {', '.join(missing)}")
    return problems


def mix_problems(case_file: CaseFile) -> list[str]:
    if case_file.mix is None:
        return []
    counts = Counter(tag for case in case_file.cases for tag in case.tags)
    problems = []
    for tag in sorted(set(case_file.mix) | set(counts)):
        want, have = case_file.mix.get(tag, 0), counts.get(tag, 0)
        if want != have:
            problems.append(f"mix: tag {tag} has {have} cases, mix says {want}")
    return problems


def split_problems(case_file: CaseFile) -> list[str]:
    if case_file.split_test is None:
        return []
    have = sum(case.split == "test" for case in case_file.cases)
    if have == case_file.split_test:
        return []
    return [f"split: {have} test cases, split_test says {case_file.split_test}"]


def check(case_file: CaseFile) -> list[str]:
    """Every problem with the labels, in a fixed order; an empty list means the file is ready."""
    return missing_labels(case_file) + mix_problems(case_file) + split_problems(case_file)


@dataclass(frozen=True)
class Agreement:
    kappa: float
    elements: int
    cases: int


def _label(value: object) -> str:
    return json.dumps(value, sort_keys=True)


def label_agreement(cases: Sequence[Case]) -> Agreement | None:
    """Cohen's kappa between `expected` and `second` over elements both label; None without a second set."""
    pairs = [
        (case.id, _label(case.expected[key]), _label(value))
        for case in sorted(cases, key=lambda c: c.id)
        if case.second is not None
        for key, value in sorted(case.second.items())
        if key in case.expected
    ]
    if not pairs:
        return None
    kappa = cohen_kappa([a for _, a, _ in pairs], [b for _, _, b in pairs])
    return Agreement(kappa, len(pairs), len({case_id for case_id, _, _ in pairs}))


def _eval_dir(root: Path, app: str) -> Path:
    return root / app / "eval"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m devkit_evals.labels", description=__doc__)
    ap.add_argument("command", choices=("check", "freeze"))
    ap.add_argument("--app", required=True)
    ap.add_argument("--root", type=Path, default=Path.cwd())
    args = ap.parse_args(argv)
    eval_dir = _eval_dir(args.root, args.app)
    try:
        case_file = load_cases(eval_dir)
    except EvalError as exc:
        print(f"labels: {exc}", file=sys.stderr)
        return 1
    if args.command == "freeze":
        digest = write_digest(eval_dir, case_file.cases)
        held_out = sum(c.split == "test" for c in case_file.cases)
        print(f"labels: froze {held_out} test cases of {args.app} as {digest[:12]}")
        return 0
    problems = check(case_file)
    for problem in problems:
        print(f"labels: {args.app}: {problem}", file=sys.stderr)
    print(f"labels: {args.app}: {len(problems)} problems in {len(case_file.cases)} cases")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
