from decimal import Decimal

CENTS = Decimal("0.01")


def total(prices: list[Decimal]) -> Decimal:
    return sum(prices, Decimal(0)).quantize(CENTS)
