"""CLI: `python -m devkit_evals.cost --app <app> [--sample]`: tokens, cost and latency per model call.

Reads `<app>/eval/calls.jsonl` (or `calls.sample.jsonl`) and the prices in `models.yaml`. A price is
`models.<label>.price: {input_usd_per_mtok: <float>, output_usd_per_mtok: <float>}`. A model without a price
prints `cost: no price` instead of a guess. Exit 0 with a report, 2 when the files cannot be read or hold no calls.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import yaml

from devkit_evals.calls import CALLS_FILE, SAMPLE_CALLS_FILE, CallRow, read_calls
from devkit_evals.metrics import percentile

MODELS_FILE = "models.yaml"
PRICE_KEY = "price"
INPUT_PRICE = "input_usd_per_mtok"
OUTPUT_PRICE = "output_usd_per_mtok"
PER_MTOK = 1_000_000
PER_K_CALLS = 1_000


@dataclass(frozen=True)
class Price:
    input_usd_per_mtok: float
    output_usd_per_mtok: float

    def usd(self, input_tokens: int, output_tokens: int) -> float:
        return (input_tokens * self.input_usd_per_mtok + output_tokens * self.output_usd_per_mtok) / PER_MTOK


@dataclass(frozen=True)
class ModelCost:
    model: str
    n: int
    input_tokens_per_call: float
    output_tokens_per_call: float
    usd_per_call: float | None
    p50_ms: float
    p95_ms: float
    degraded: int


def load_prices(models_file: Path) -> dict[str, Price]:
    """Prices by model label; a model without both price fields is left out."""
    doc = yaml.safe_load(models_file.read_text(encoding="utf-8")) or {}
    models = doc.get("models", {}) if isinstance(doc, Mapping) else {}
    prices = {}
    for label, entry in sorted(models.items()):
        price = entry.get(PRICE_KEY) if isinstance(entry, Mapping) else None
        if isinstance(price, Mapping) and INPUT_PRICE in price and OUTPUT_PRICE in price:
            prices[label] = Price(float(price[INPUT_PRICE]), float(price[OUTPUT_PRICE]))
    return prices


def summarise(rows: Sequence[CallRow], prices: Mapping[str, Price]) -> tuple[ModelCost, ...]:
    out = []
    for model in sorted({r.model for r in rows}):
        mine = [r for r in rows if r.model == model]
        n = len(mine)
        tokens_in, tokens_out = sum(r.input_tokens for r in mine), sum(r.output_tokens for r in mine)
        price = prices.get(model)
        latencies = [float(r.latency_ms) for r in mine]
        out.append(
            ModelCost(
                model=model,
                n=n,
                input_tokens_per_call=tokens_in / n,
                output_tokens_per_call=tokens_out / n,
                usd_per_call=price.usd(tokens_in, tokens_out) / n if price else None,
                p50_ms=percentile(latencies, 0.50),
                p95_ms=percentile(latencies, 0.95),
                degraded=sum(r.degraded for r in mine),
            )
        )
    return tuple(out)


def format_line(cost: ModelCost) -> str:
    money = (
        f"cost {cost.usd_per_call:.6f} USD/call, {cost.usd_per_call * PER_K_CALLS:.4f} USD per 1,000 calls"
        if cost.usd_per_call is not None
        else f"cost: no price (set models.{cost.model}.{PRICE_KEY}.{INPUT_PRICE} and .{OUTPUT_PRICE})"
    )
    return (
        f"{cost.model}: n={cost.n} calls ({cost.degraded} degraded); "
        f"tokens/call in {cost.input_tokens_per_call:.1f} out {cost.output_tokens_per_call:.1f}; "
        f"{money}; latency p50 {cost.p50_ms:.0f} ms p95 {cost.p95_ms:.0f} ms"
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m devkit_evals.cost", description=__doc__)
    ap.add_argument("--app", required=True)
    ap.add_argument("--sample", action="store_true", help="read calls.sample.jsonl from a sample-only run")
    ap.add_argument("--root", type=Path, default=Path.cwd())
    args = ap.parse_args(argv)
    calls_path = args.root / args.app / "eval" / (SAMPLE_CALLS_FILE if args.sample else CALLS_FILE)
    try:
        rows = read_calls(calls_path)
        prices = load_prices(args.root / MODELS_FILE)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        print(f"cost: {args.app}: cannot read inputs ({type(exc).__name__}: {exc})", file=sys.stderr)
        return 2
    if not rows:
        print(f"cost: {args.app}: {calls_path} holds no model calls; did the task return traced(...)?", file=sys.stderr)
        return 2
    for cost in summarise(rows, prices):
        print(f"cost: {args.app}: {format_line(cost)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
