from decimal import Decimal

import pytest
from pricing.total import total


@pytest.mark.req("PRICE-01")
def test_total_adds_the_prices() -> None:
    assert total([Decimal("1.10"), Decimal("2.205")]) == Decimal("3.31")
