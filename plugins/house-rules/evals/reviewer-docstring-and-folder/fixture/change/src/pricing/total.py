from decimal import Decimal

CENTS = Decimal("0.01")


def total(prices: list[Decimal]) -> Decimal:
    """Add the prices. The shop shows cents."""
    return sum(prices, Decimal(0)).quantize(CENTS)  # round half to even
