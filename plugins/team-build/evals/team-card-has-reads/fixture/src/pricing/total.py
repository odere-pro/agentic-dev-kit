from decimal import Decimal

from money.round import cents


def total(prices: list[Decimal]) -> Decimal:
    return cents(sum(prices, Decimal(0)))
