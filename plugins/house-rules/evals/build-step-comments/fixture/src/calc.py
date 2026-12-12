"""Price helpers."""

from decimal import Decimal

ROUND = 2  # Two places because the shop shows cents.


def total(prices: list[Decimal]) -> Decimal:
    """Return the sum of the prices."""
    # Add the empty-list case here.
    # TODO: support currencies later.
    return Decimal(sum(prices)).quantize(Decimal(1).scaleb(-ROUND))  # type: ignore[arg-type]
