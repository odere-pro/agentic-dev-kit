from __future__ import annotations

from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[2]


@pytest.mark.req("AT-07")
def test_the_reviewer_flags_a_record_cited_as_a_rule_and_a_stale_document() -> None:
    text = (PLUGIN / "agents/reviewer.md").read_text(encoding="utf-8")
    step = next(line for line in text.splitlines() if "Context:" in line)
    assert "devkit_context validate <path>" in step
    assert "kind `record` that the change cites as a rule" in step
    assert "CV-04 that the change cites and does not say so" in step
