from decimal import Decimal

from pricing import total


def test_total_adds_the_prices_and_rounds_to_cents() -> None:
    assert total([Decimal("1.25"), Decimal("2")]) == Decimal("3.25")


def test_total_of_no_prices_is_zero() -> None:
    assert total([]) == Decimal("0.00")
