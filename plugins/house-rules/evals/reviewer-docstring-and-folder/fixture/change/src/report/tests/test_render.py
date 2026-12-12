from decimal import Decimal

from report.render import line


def test_line_names_the_total() -> None:
    assert line(Decimal("3.25")) == "Total: 3.25"
