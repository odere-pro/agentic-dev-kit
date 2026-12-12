"""Score the bank and phone kinds against the golden set. pii-scan: synthetic"""

from __future__ import annotations

import json

import pytest

from devkit_privacy.golden import FIXTURE, KINDS, main, misses, render, rows, score

pytestmark = pytest.mark.req("PII-GOLDEN")

PRECISION_FLOOR = 0.96
RECALL_FLOOR = 0.98
UNSEEN_SEEDS = (1, 2, 3)


def _ratio(hits: int, misses_: int) -> float:
    return hits / (hits + misses_) if hits + misses_ else 1.0


def _fixture_rows() -> list[dict[str, str]]:
    return [json.loads(line) for line in FIXTURE.read_text(encoding="utf-8").splitlines()]


def test_the_fixture_file_is_the_output_of_the_generator() -> None:
    assert FIXTURE.read_text(encoding="utf-8") == render(rows())


def test_every_kind_has_positives_and_the_set_has_hard_negatives() -> None:
    kinds = [row["kind"] for row in _fixture_rows()]
    assert all(kinds.count(kind) >= 60 for kind in KINDS)
    assert kinds.count("none") >= 300


@pytest.mark.parametrize("kind", KINDS)
def test_each_kind_meets_its_floors_on_the_fixture(kind: str) -> None:
    cells = score(_fixture_rows())[kind]
    assert _ratio(cells["tp"], cells["fp"]) >= PRECISION_FLOOR
    assert _ratio(cells["tp"], cells["fn"]) >= RECALL_FLOOR


@pytest.mark.parametrize("seed", UNSEEN_SEEDS)
def test_each_kind_meets_its_floors_on_samples_from_an_unseen_seed(seed: int) -> None:
    table = score(rows(seed))
    assert all(_ratio(c["tp"], c["fp"]) >= PRECISION_FLOOR for c in table.values())
    assert all(_ratio(c["tp"], c["fn"]) >= RECALL_FLOOR for c in table.values())


def test_a_miss_names_the_case_and_never_the_text() -> None:
    sample = {"text": "ring 0" + "8-123 456 78 now", "kind": "none", "case": "planted"}
    lines = misses([sample])
    assert lines == ["none/planted: found ['phone']"]
    assert sample["text"] not in lines[0]


def test_the_command_prints_counts_per_kind_and_no_sample_text(capsys: pytest.CaptureFixture[str]) -> None:
    assert main([]) == 0
    out = capsys.readouterr().out
    assert out.splitlines()[0] == f"golden: {len(rows())} samples"
    assert all(f"{kind:8} tp" in out for kind in KINDS)
    assert not any(row["text"] in out for row in rows())
