"""Sum the prices of one order and print the total."""

import argparse
from decimal import Decimal


def main(argv: list[str] | None = None) -> int:
    """Read the prices. Decimal keeps the cents exact, a float does not."""
    parser = argparse.ArgumentParser(prog="total", description=__doc__)
    parser.add_argument("prices", nargs="+", type=Decimal)
    args = parser.parse_args(argv)
    print(sum(args.prices))
    return 0
