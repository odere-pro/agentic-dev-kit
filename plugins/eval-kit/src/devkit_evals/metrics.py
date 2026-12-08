"""Eval metrics in plain Python.

pass^k from lab-sectioning-voting, Cohen's kappa from lab-judge-kappa, Wilson interval and
percentile from budget-buddy `scripts/eval_metrics.py`. All are the user's own earlier work.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Sequence
from math import comb

Z95 = 1.959964


def pass_at_k_all(results_per_run: Sequence[Sequence[bool]], k: int) -> float:
    """Share of cases where k runs picked from n all pass: mean of C(c, k) / C(n, k)."""
    runs = len(results_per_run)
    if runs == 0:
        raise ValueError("results_per_run is empty")
    if not 1 <= k <= runs:
        raise ValueError(f"k must be between 1 and {runs}, not {k}")
    cases = len(results_per_run[0])
    if cases == 0 or any(len(run) != cases for run in results_per_run):
        raise ValueError("every run must score the same, non-empty list of cases")
    passes = [sum(bool(run[q]) for run in results_per_run) for q in range(cases)]
    return sum(comb(c, k) / comb(runs, k) for c in passes) / cases


def cohen_kappa(a: Sequence[str], b: Sequence[str]) -> float:
    """Agreement between two raters beyond chance: (po - pe) / (1 - pe)."""
    if len(a) != len(b) or not a:
        raise ValueError("raters must label the same, non-empty list of cases")
    total = len(a)
    observed = sum(x == y for x, y in zip(a, b, strict=True)) / total
    ca, cb = Counter(a), Counter(b)
    expected = sum(ca[c] * cb[c] for c in ca) / (total * total)
    if expected == 1.0:
        return 1.0 if observed == 1.0 else 0.0
    return (observed - expected) / (1.0 - expected)


def wilson(hits: int, n: int) -> tuple[float, float]:
    """95% Wilson interval of hits out of n; (0, 0) when n is 0."""
    if n == 0:
        return (0.0, 0.0)
    p, d = hits / n, 1 + Z95 * Z95 / n
    centre = (p + Z95 * Z95 / (2 * n)) / d
    half = Z95 * math.sqrt(p * (1 - p) / n + Z95 * Z95 / (4 * n * n)) / d
    return (max(0.0, centre - half), min(1.0, centre + half))


def percentile(values: Sequence[float], p: float) -> float:
    """Nearest-rank percentile (0 < p <= 1); 0 for no values."""
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[max(0, math.ceil(p * len(ordered)) - 1)]


def recall(*, hits: int, total: int) -> float:
    return hits / total if total else 0.0
