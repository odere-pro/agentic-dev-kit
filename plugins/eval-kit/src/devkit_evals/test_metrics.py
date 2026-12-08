import pytest

from devkit_evals.metrics import cohen_kappa, pass_at_k_all, percentile, recall, wilson

pytestmark = pytest.mark.req("EK-01")


def test_pass_k_equals_share_passing_every_run_when_k_is_n() -> None:
    runs = [[True, True, False], [True, False, False]]
    assert pass_at_k_all(runs, 2) == pytest.approx(1 / 3)
    assert pass_at_k_all(runs, 1) == pytest.approx(0.5)


def test_pass_k_rejects_bad_k() -> None:
    with pytest.raises(ValueError, match="k must be"):
        pass_at_k_all([[True]], 2)


def test_kappa_perfect_and_chance() -> None:
    assert cohen_kappa(["a", "b"], ["a", "b"]) == 1.0
    assert cohen_kappa(["a", "a"], ["a", "a"]) == 1.0
    assert cohen_kappa(["a", "b", "a", "b"], ["a", "a", "b", "b"]) == pytest.approx(0.0)


def test_wilson_interval_contains_the_rate() -> None:
    low, high = wilson(17, 20)
    assert low < 0.85 < high
    assert wilson(0, 0) == (0.0, 0.0)


def test_percentile_nearest_rank() -> None:
    assert percentile([1.0, 2.0, 3.0, 4.0], 0.95) == 4.0
    assert percentile([], 0.5) == 0.0


def test_recall_counts_hits() -> None:
    assert recall(hits=9, total=10) == 0.9
    assert recall(hits=0, total=0) == 0.0
