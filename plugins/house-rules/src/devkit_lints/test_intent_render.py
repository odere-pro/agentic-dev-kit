from __future__ import annotations

import pytest

from devkit_lints.intent_render import FLAG_PRIVATE, NO_ENTRY, IntentRow, assert_cell, entry_cell, render

pytestmark = pytest.mark.req("SO-07")

MUSTS = [{"id": "A-M1", "given": "g", "when": "w", "then": "t"}, {"id": "A-M2"}]


def _row(**change: object) -> IntentRow:
    data: dict[str, object] = {
        "req_ids": frozenset({"A-M1"}),
        "path": "tests/test_a.py",
        "name": "test_a",
        "entry_points": ("run",),
        "asserts": ("out == '***'",),
        "flags": (),
    }
    return IntentRow(**{**data, **change})  # type: ignore[arg-type]


def test_the_page_has_a_section_per_must_and_counts_the_gaps() -> None:
    page = render("app", MUSTS, [_row(), _row(name="test_b", flags=(FLAG_PRIVATE,))])
    assert "**Bottom line:** 2 Musts, 1 with a test, 1 with no test. 1 tests carry a flag." in page
    assert "| `tests/test_a.py::test_a` | `run` | 1: `out == '***'` | - |" in page
    assert "| `tests/test_a.py::test_b` | `run` | 1: `out == '***'` | private helper |" in page
    assert "## A-M2\n\n- Given: \n- When: \n- Then: \n- Tests: no test" in page


def test_long_cells_are_clipped_and_pipes_are_masked() -> None:
    asserts = ("a | b", "x" * 100, "third")
    assert assert_cell(asserts) == f"3: `a / b`; `{'x' * 67}...`; +1 more"
    assert assert_cell(()) == "no assert"
    assert entry_cell(("a", "b", "c", "d")) == "`a`, `b`, `c` +1 more"
    assert entry_cell(()) == NO_ENTRY
