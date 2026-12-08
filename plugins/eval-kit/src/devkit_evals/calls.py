"""Per-call usage for cost and latency: what a task reports, and the `eval/calls.jsonl` file the runner writes.

A task that calls the gateway returns `traced(output, *gateway_results)`. The runner gives the scorer the
output and keeps one row per call: ids, model label, token counts and timings. Never text.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from devkit_evals.runner import TaskResult

CALLS_FILE = "calls.jsonl"
SAMPLE_CALLS_FILE = "calls.sample.jsonl"


def calls_name(sample: bool, chain: int | None) -> str:
    """`calls.jsonl` for a model run, `calls.chain-<n>.jsonl` for a chain run; a sample run adds `sample`."""
    stem = "calls.sample" if sample else "calls"
    return f"{stem}.jsonl" if chain is None else f"{stem}.chain-{chain}.jsonl"


class GatewayLike(Protocol):
    """The fields of `a gateway result` that usage needs."""

    @property
    def model(self) -> str: ...
    @property
    def degraded(self) -> bool: ...
    @property
    def latency_ms(self) -> int: ...
    @property
    def input_tokens(self) -> int: ...
    @property
    def output_tokens(self) -> int: ...


@dataclass(frozen=True)
class CallStat:
    model: str
    input_tokens: int
    output_tokens: int
    latency_ms: int
    degraded: bool = False


@dataclass(frozen=True)
class Traced:
    """A task output plus the model calls that produced it."""

    output: object
    calls: tuple[CallStat, ...] = ()


def call_stat(result: GatewayLike) -> CallStat:
    return CallStat(result.model, result.input_tokens, result.output_tokens, result.latency_ms, result.degraded)


def traced(output: object, *results: GatewayLike) -> Traced:
    return Traced(output, tuple(call_stat(r) for r in results))


def unwrap(value: object) -> tuple[object, tuple[CallStat, ...]]:
    if isinstance(value, Traced):
        return value.output, value.calls
    return value, ()


@dataclass(frozen=True)
class CallRow:
    task: str
    case_id: str
    run: int
    model: str
    input_tokens: int
    output_tokens: int
    latency_ms: int
    degraded: bool


def call_rows(results: Sequence[TaskResult]) -> list[CallRow]:
    return [
        CallRow(result.name, r.case_id, r.run, c.model, c.input_tokens, c.output_tokens, c.latency_ms, c.degraded)
        for result in results
        for run in result.runs
        for r in run
        for c in r.calls
    ]


def write_calls(path: Path, rows: Iterable[CallRow]) -> int:
    """Write one JSON object per call; return the number of rows. An empty run still replaces an old file."""
    lines = [json.dumps(asdict(r), sort_keys=True) for r in rows]
    path.write_text("".join(f"{line}\n" for line in lines), encoding="utf-8")
    return len(lines)


def read_calls(path: Path) -> tuple[CallRow, ...]:
    """Read `calls.jsonl`; a bad line raises ValueError naming the line number, never its content."""
    rows = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            rows.append(CallRow(**json.loads(line)))
        except (json.JSONDecodeError, TypeError) as exc:
            raise ValueError(f"{path}: line {number} is not a call row ({type(exc).__name__})") from exc
    return tuple(rows)
