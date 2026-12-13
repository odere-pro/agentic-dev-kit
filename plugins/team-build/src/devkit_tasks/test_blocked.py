from __future__ import annotations

import pytest

from devkit_tasks.blocked import appended, blocked_ids, entry

pytestmark = pytest.mark.req("R5-S7")


def test_entry_uses_the_line_the_workflow_writes() -> None:
    assert entry("T2", (1, 0), "no fix") == "- T2: blocked after 2 fix rounds. Exit codes: 1, 0. Reason: no fix"


def test_entry_folds_a_multi_line_reason_into_one_line() -> None:
    assert "\n" not in entry("T2", (1,), "a\nb   c")
    assert entry("T2", (1,), "a\nb   c").endswith("Reason: a b c")


def test_blocked_ids_reads_both_line_forms_of_the_workflows() -> None:
    text = (
        "- T-1 Some title: blocked after 2 failed QA checks (lane qa, plan v1).\n"
        "  - ac: fix\n"
        "- KIT-T4: blocked after 2 fix rounds. Exit codes: 1.\n"
        "note\n"
    )
    assert blocked_ids(text) == frozenset({"T-1", "KIT-T4"})


def test_blocked_ids_of_an_empty_file_is_empty() -> None:
    assert blocked_ids("") == frozenset()


def test_appended_adds_a_new_line_to_a_file_without_a_final_newline() -> None:
    assert appended("- A: x", "- B: y") == "- A: x\n- B: y\n"
    assert appended("", "- B: y") == "- B: y\n"
    assert appended("- A: x\n", "- B: y") == "- A: x\n- B: y\n"
