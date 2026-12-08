from __future__ import annotations

import asyncio
from collections.abc import Collection

import pytest

from devkit_evals.calls import CallStat, Traced
from devkit_evals.chain import ChainCall, ChainExhausted, run_chain
from devkit_evals.selection import Selection

pytestmark = pytest.mark.req("EK-13")

A, B, C = "local/fake-a", "cloud/fake-b", "cloud/fake-c"


class Clock:
    def __init__(self) -> None:
        self.t = 0.0

    def __call__(self) -> float:
        return self.t


def _call(clock: Clock, down: set[str], slow: dict[str, float], seen: list[tuple[str, float]]) -> ChainCall:
    async def call(ref: str, limit_s: float) -> Traced:
        seen.append((ref, limit_s))
        clock.t += slow.get(ref, 0.1)
        if ref in down:
            raise ConnectionError("down")
        return Traced({"by": ref}, (CallStat(ref, 10, 5, 20),))

    return call


def _run(
    selection: Selection, down: Collection[str] = (), slow: dict[str, float] | None = None
) -> tuple[Traced, list[tuple[str, float]]]:
    clock = Clock()
    seen: list[tuple[str, float]] = []
    out = asyncio.run(run_chain(selection, _call(clock, set(down), slow or {}, seen), clock))
    return out, seen


def test_chain_local_down_then_next_model_answers() -> None:
    out, seen = _run(Selection(1, (A, B), (), 10.0), down={A})
    assert out.output == {"by": B}
    assert [c.model for c in out.calls] == [B]
    assert out.calls[0].degraded
    assert [ref for ref, _ in seen] == [A, B]


def test_chain_first_model_answers_is_not_degraded() -> None:
    out, _ = _run(Selection(1, (A, B), (), 10.0))
    assert out.calls[0].model == A and not out.calls[0].degraded


@pytest.mark.req("EK-14")
def test_chain_slow_first_model_hands_the_turn_on() -> None:
    selection = Selection(2, (B, C, A), (2.0, 3.0), 9.0)
    out, seen = _run(selection, slow={B: 2.5})
    assert out.output == {"by": C}
    assert [ref for ref, _ in seen] == [B, C]


@pytest.mark.req("EK-15")
def test_chain_limits_come_from_the_selection_and_the_rest_of_total() -> None:
    selection = Selection(2, (B, C, A), (2.0, 3.0), 9.0)
    _, seen = _run(selection, down={B, C})
    assert seen[0] == (B, 2.0)
    assert seen[1] == (C, 3.0)
    assert seen[2][0] == A
    assert seen[2][1] == pytest.approx(9.0 - 0.2)


@pytest.mark.req("EK-15")
def test_chain_missing_limit_entry_uses_the_rest_of_total() -> None:
    _, seen = _run(Selection(1, (A, B), (), 10.0), down={A})
    assert seen[1][1] == pytest.approx(9.9)


@pytest.mark.req("EK-14")
def test_chain_all_models_fail_raises_exhausted() -> None:
    with pytest.raises(ChainExhausted):
        _run(Selection(1, (A, B), (), 10.0), down={A, B})


@pytest.mark.req("EK-14")
def test_chain_spent_total_stops_before_the_next_call() -> None:
    with pytest.raises(ChainExhausted):
        _run(Selection(1, (A, B), (), 1.0), down={A}, slow={A: 1.5})


@pytest.mark.req("EK-15")
def test_chain_real_timeout_gives_the_turn_on() -> None:
    async def call(ref: str, limit_s: float) -> Traced:
        if ref == A:
            await asyncio.Event().wait()
        return Traced({"by": ref}, (CallStat(ref, 1, 1, 1),))

    selection = Selection(1, (A, B), (0.01,), 10.0)
    out = asyncio.run(run_chain(selection, call, Clock()))
    assert out.output == {"by": B}
