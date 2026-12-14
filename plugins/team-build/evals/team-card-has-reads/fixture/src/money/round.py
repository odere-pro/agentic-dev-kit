from decimal import ROUND_HALF_UP, Decimal

CENTS = Decimal("0.01")


def cents(amount: Decimal) -> Decimal:
    return amount.quantize(CENTS, rounding=ROUND_HALF_UP)
