from decimal import Decimal

import pytest
from money.round import cents


@pytest.mark.req("MONEY-01")
def test_cents_rounds_half_up() -> None:
    assert cents(Decimal("1.005")) == Decimal("1.01")
