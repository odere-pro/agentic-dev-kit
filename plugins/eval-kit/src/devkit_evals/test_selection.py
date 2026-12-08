from __future__ import annotations

import itertools
import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from devkit_evals.calls import CallStat, Traced
from devkit_evals.cases import Case, EvalError
from devkit_evals.chain import run_chain
from devkit_evals.run import main as run_main
from devkit_evals.selection import Selection, load_selection
from devkit_evals.test_runner import APP, _write_app

pytestmark = pytest.mark.req("EK-09")

FIXTURES = Path(__file__).resolve().parents[2] / "tests" / "fixtures"
CHAINS = FIXTURES / "chains" / "models.yaml"
PAIRS = FIXTURES / "pairs" / "models.yaml"
NOW = datetime(2026, 12, 2, 9, 30, tzinfo=UTC)
SEEN: list[tuple[str, str]] = []
DOWN: set[str] = set()
SLOW: set[str] = set()
SECRET = "sk-test-value-123"
A, B, C = "local/fake-a", "cloud/fake-b", "cloud/fake-c"


class Clock:
    t = 0.0

    def __call__(self) -> float:
        return self.t


async def answer(case: Case, selection: Selection) -> object:
    clock = Clock()

    async def call(ref: str, limit_s: float) -> Traced:
        SEEN.append((case.id, ref))
        clock.t += limit_s + 1 if ref in SLOW else 0.1
        if ref in DOWN:
            raise ConnectionError("down")
        wrong = {"ecg": "present"} if case.id == "c2" else {}
        return Traced({**case.expected, **wrong}, (CallStat(ref, 80, 20, 40),))

    return await run_chain(selection, call, clock)


def _run(root: Path, *extra: str) -> int:
    ticks = itertools.count()
    argv = ["--app", APP, "--root", str(root), "--task", "devkit_evals.test_selection:answer", *extra]
    return run_main(argv, now=NOW, timer=lambda: float(next(ticks)))


def _calls(eval_dir: Path, name: str) -> list[dict[str, object]]:
    return [json.loads(line) for line in (eval_dir / name).read_text(encoding="utf-8").splitlines()]


@pytest.fixture(autouse=True)
def _fresh(monkeypatch: pytest.MonkeyPatch) -> None:
    SEEN.clear()
    DOWN.clear()
    SLOW.clear()
    monkeypatch.setenv("ROUTER_API_KEY", SECRET)


@pytest.mark.req("EK-10")
def test_selection_chain_two_reads_models_limits_and_total() -> None:
    assert load_selection(CHAINS, 2, None, {"ROUTER_API_KEY": "x"}) == Selection(2, (B, C, A), (2.0, 3.0), 9.0)


@pytest.mark.req("EK-10")
def test_selection_chain_without_limits_defaults_total_to_ten() -> None:
    found = load_selection(CHAINS, 3, None, {})
    assert found == Selection(3, (A,), (), 10.0)


@pytest.mark.req("EK-10")
def test_selection_run_one_pairs_entry_reads_as_a_chain_of_two() -> None:
    assert load_selection(PAIRS, 1, None, {}) == Selection(1, ("local/fake-a", "local/fake-b"), (), 10.0)


def test_selection_model_ref_is_a_chain_of_one() -> None:
    assert load_selection(CHAINS, None, A, {}) == Selection(None, (A,), (), 10.0)


@pytest.mark.parametrize(("chain", "model"), [(None, None), (1, A)])
def test_selection_both_or_neither_is_an_error(chain: int | None, model: str | None) -> None:
    with pytest.raises(EvalError, match="--chain or --model"):
        load_selection(CHAINS, chain, model, {})


@pytest.mark.req("EK-11")
@pytest.mark.parametrize("chain", [0, 9, -1])
def test_selection_unknown_chain_lists_the_numbers(chain: int) -> None:
    with pytest.raises(EvalError, match=r"chain .* exist.*1, 2, 3"):
        load_selection(CHAINS, chain, None, {})


def test_selection_unknown_model_ref_is_an_error() -> None:
    with pytest.raises(EvalError, match="local/nope"):
        load_selection(CHAINS, None, "local/nope", {})


def test_selection_chain_without_models_file_is_an_error() -> None:
    with pytest.raises(EvalError, match="--models"):
        load_selection(None, 1, None, {})


@pytest.mark.req("EK-11")
def test_selection_duplicate_chain_number_is_an_error(tmp_path: Path) -> None:
    text = CHAINS.read_text(encoding="utf-8") + '  other:\n    chains:\n      "1":\n        models: [local/fake-a]\n'
    models = tmp_path / "models.yaml"
    models.write_text(text, encoding="utf-8")
    with pytest.raises(EvalError, match="more than once"):
        load_selection(models, 1, None, {})


@pytest.mark.req("EK-11")
def test_selection_pairs_with_chains_is_an_error(tmp_path: Path) -> None:
    text = CHAINS.read_text(encoding="utf-8") + "pairs:\n  - default: local/fake-a\n    fallback: cloud/fake-b\n"
    models = tmp_path / "models.yaml"
    models.write_text(text, encoding="utf-8")
    with pytest.raises(EvalError, match="pairs"):
        load_selection(models, 1, None, {})


@pytest.mark.req("EK-12")
def test_selection_chain_with_cloud_model_and_empty_key_is_an_error() -> None:
    with pytest.raises(EvalError, match="ROUTER_API_KEY"):
        load_selection(CHAINS, 1, None, {"ROUTER_API_KEY": " "})


def test_chain_both_options_exit_two_before_any_call(tmp_path: Path) -> None:
    _write_app(tmp_path, sample=False)
    assert _run(tmp_path, "--chain", "1", "--model", A, "--models", str(CHAINS)) == 2
    assert SEEN == []


def test_pair_with_chain_exits_two_before_any_call(tmp_path: Path) -> None:
    _write_app(tmp_path, sample=False)
    assert _run(tmp_path, "--chain", "1", "--pair", "1", "--models", str(CHAINS)) == 2
    assert SEEN == []


def test_chain_neither_option_exits_two_before_any_call(tmp_path: Path) -> None:
    _write_app(tmp_path, sample=False)
    assert _run(tmp_path, "--models", str(CHAINS)) == 2
    assert SEEN == []


@pytest.mark.req("EK-11")
def test_chain_unknown_number_exits_two_and_lists_numbers(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _write_app(tmp_path, sample=False)
    assert _run(tmp_path, "--chain", "9", "--models", str(CHAINS)) == 2
    assert "1, 2, 3" in capsys.readouterr().err
    assert SEEN == []


@pytest.mark.req("EK-16")
def test_chain_one_local_down_next_model_answers_and_rows_name_it(tmp_path: Path) -> None:
    eval_dir = _write_app(tmp_path, sample=False)
    DOWN.add(A)
    assert _run(tmp_path, "--chain", "1", "--runs", "2", "--models", str(CHAINS)) in {0, 1}
    text = (eval_dir / "RESULTS.chain-1.md").read_text(encoding="utf-8")
    assert f"- Chain: 1 ({A}, {B})" in text
    assert f"| c2 | dev | 2 | {B} | ecg: expected 'missing', got 'present' |" in text
    rows = _calls(eval_dir, "calls.chain-1.jsonl")
    assert len(rows) == 6
    assert {row["model"] for row in rows} == {B}
    assert all(row["degraded"] for row in rows)
    assert not (eval_dir / "RESULTS.md").exists()
    assert not (eval_dir / "calls.jsonl").exists()


@pytest.mark.req("EK-14")
def test_chain_two_first_cloud_model_slow_next_model_answers(tmp_path: Path) -> None:
    eval_dir = _write_app(tmp_path, sample=False)
    SLOW.add(B)
    assert _run(tmp_path, "--chain", "2", "--runs", "1", "--models", str(CHAINS)) in {0, 1}
    assert {row["model"] for row in _calls(eval_dir, "calls.chain-2.jsonl")} == {C}
    text = (eval_dir / "RESULTS.chain-2.md").read_text(encoding="utf-8")
    assert f"- Chain: 2 ({B}, {C}, {A})" in text


def test_chain_one_answers_with_model_one_when_up(tmp_path: Path) -> None:
    eval_dir = _write_app(tmp_path, sample=False)
    assert _run(tmp_path, "--chain", "1", "--runs", "1", "--models", str(CHAINS)) in {0, 1}
    assert {row["model"] for row in _calls(eval_dir, "calls.chain-1.jsonl")} == {A}
    assert not any(row["degraded"] for row in _calls(eval_dir, "calls.chain-1.jsonl"))


@pytest.mark.req("EK-12")
@pytest.mark.parametrize("value", [None, "", "  "])
def test_chain_key_missing_exits_two_names_variable_and_writes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], value: str | None
) -> None:
    eval_dir = _write_app(tmp_path, sample=False)
    monkeypatch.delenv("ROUTER_API_KEY", raising=False)
    if value is not None:
        monkeypatch.setenv("ROUTER_API_KEY", value)
    assert _run(tmp_path, "--chain", "1", "--models", str(CHAINS)) == 2
    assert "ROUTER_API_KEY" in capsys.readouterr().err
    assert SEEN == []
    assert not list(eval_dir.glob("calls*")) and not list(eval_dir.glob("RESULTS*"))


def test_chain_with_key_set_never_prints_it(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    eval_dir = _write_app(tmp_path, sample=False)
    assert _run(tmp_path, "--chain", "2", "--runs", "1", "--models", str(CHAINS)) in {0, 1}
    out = capsys.readouterr()
    written = "".join(p.read_text(encoding="utf-8") for p in eval_dir.glob("*chain-2*"))
    assert SECRET not in out.out + out.err + written


@pytest.mark.req("EK-10")
def test_pair_one_of_a_run_one_file_writes_chain_one_results(tmp_path: Path) -> None:
    eval_dir = _write_app(tmp_path, sample=False)
    assert _run(tmp_path, "--pair", "1", "--runs", "1", "--models", str(PAIRS)) in {0, 1}
    assert (eval_dir / "RESULTS.chain-1.md").exists()
    assert not list(eval_dir.glob("RESULTS.pair-*"))


def test_model_run_needs_no_router_key(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    eval_dir = _write_app(tmp_path, sample=False)
    monkeypatch.delenv("ROUTER_API_KEY", raising=False)
    assert _run(tmp_path, "--model", A, "--runs", "1", "--models", str(CHAINS)) in {0, 1}
    text = (eval_dir / "RESULTS.md").read_text(encoding="utf-8")
    assert f"- Model: {A}" in text
    assert f"| c2 | dev | 1 | {A} | ecg:" in text
    assert not list(eval_dir.glob("RESULTS.chain-*"))


def test_model_run_with_router_model_checks_the_key(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _write_app(tmp_path, sample=False)
    monkeypatch.delenv("ROUTER_API_KEY", raising=False)
    assert _run(tmp_path, "--model", B, "--models", str(CHAINS)) == 2
    assert "ROUTER_API_KEY" in capsys.readouterr().err
    assert SEEN == []
