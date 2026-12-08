from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from devkit_evals.calls import CallRow, write_calls
from devkit_evals.cost import main as cost_main

pytestmark = pytest.mark.req("EK-01")

APP = "demo-app"
PRICED = "openrouter/priced"
UNPRICED = "local/free"


def _row(model: str, run: int, latency_ms: int, tokens_in: int = 1000, tokens_out: int = 200) -> CallRow:
    return CallRow("model", f"c{run}", run, model, tokens_in, tokens_out, latency_ms, False)


def _write(root: Path, rows: list[CallRow], name: str = "calls.jsonl") -> None:
    eval_dir = root / APP / "eval"
    eval_dir.mkdir(parents=True, exist_ok=True)
    write_calls(eval_dir / name, rows)
    price = {"price": {"input_usd_per_mtok": 2.0, "output_usd_per_mtok": 6.0}}
    models = {PRICED: {"route": "openrouter", "id": "x", **price}, UNPRICED: {"route": "local", "id": "y"}}
    (root / "models.yaml").write_text(yaml.safe_dump({"schema": "models", "models": models}), encoding="utf-8")


def _cost(root: Path, *extra: str) -> int:
    return cost_main(["--app", APP, "--root", str(root), *extra])


def test_priced_model_prints_tokens_cost_latency_and_n(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _write(tmp_path, [_row(PRICED, run, latency_ms=100 * run) for run in range(1, 11)])
    assert _cost(tmp_path) == 0
    out = capsys.readouterr().out
    assert f"{PRICED}: n=10 calls (0 degraded)" in out
    assert "tokens/call in 1000.0 out 200.0" in out
    assert "cost 0.003200 USD/call, 3.2000 USD per 1,000 calls" in out
    assert "latency p50 500 ms p95 1000 ms" in out


def test_model_without_price_says_so_instead_of_guessing(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _write(tmp_path, [_row(UNPRICED, 1, 40), _row(PRICED, 1, 90)])
    assert _cost(tmp_path) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].startswith(f"cost: {APP}: {UNPRICED}: n=1")
    assert "cost: no price (set models.local/free.price.input_usd_per_mtok and .output_usd_per_mtok)" in lines[0]
    assert "USD per 1,000 calls" in lines[1]


def test_sample_flag_reads_the_sample_calls_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _write(tmp_path, [_row(PRICED, 1, 70)], name="calls.sample.jsonl")
    assert _cost(tmp_path) == 2
    assert _cost(tmp_path, "--sample") == 0
    assert "n=1 calls" in capsys.readouterr().out


def test_empty_or_bad_calls_file_exits_two(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _write(tmp_path, [])
    assert _cost(tmp_path) == 2
    assert "holds no model calls" in capsys.readouterr().err
    (tmp_path / APP / "eval" / "calls.jsonl").write_text('{"text": "secret words"}\n', encoding="utf-8")
    assert _cost(tmp_path) == 2
    err = capsys.readouterr().err
    assert "line 1 is not a call row" in err and "secret words" not in err
