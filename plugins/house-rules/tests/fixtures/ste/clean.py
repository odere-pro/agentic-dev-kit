#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright 2026 Example Corp.
"""Compute the total.

Args:
    a: The first value.

Example:
    >>> total(1)
    1
"""

import os  # noqa: F401

# total = compute(1, 2)
# if total > 3:
#     print(total)
LIMIT = 1  # type: ignore[assignment]


def total(a: int) -> int:
    """Return the total.

    :param a: The first value.
    """
    # TODO(alice) use a faster way.
    # NOTE keep this simple.
    return a
