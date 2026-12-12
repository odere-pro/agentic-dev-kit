from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import replace

from devkit_evals.calls import Traced
from devkit_evals.selection import Selection

ChainCall = Callable[[str, float], Awaitable[Traced]]
Clock = Callable[[], float]


class ChainExhausted(RuntimeError):
    pass


def model_limit(selection: Selection, position: int, spent_s: float) -> float:
    rest = selection.total_s - spent_s
    last = position == len(selection.refs) - 1
    if last or position >= len(selection.limits):
        return rest
    return min(selection.limits[position], rest)


async def _attempt(call: ChainCall, ref: str, limit_s: float, now: Clock) -> Traced | None:
    started = now()
    try:
        result = await asyncio.wait_for(call(ref, limit_s), timeout=limit_s)
    except Exception:  # noqa: BLE001
        return None
    return result if now() - started <= limit_s else None


async def run_chain(selection: Selection, call: ChainCall, now: Clock) -> Traced:
    begin = now()
    for position, ref in enumerate(selection.refs):
        limit_s = model_limit(selection, position, now() - begin)
        if limit_s <= 0:
            break
        result = await _attempt(call, ref, limit_s, now)
        if result is None:
            continue
        if position == 0:
            return result
        return Traced(result.output, tuple(replace(stat, degraded=True) for stat in result.calls))
    raise ChainExhausted(f"chain {selection.chain}: no model answered")
