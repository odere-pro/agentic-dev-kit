from __future__ import annotations

import pytest

from devkit_tasks.tasks import DONE, OPEN, TaskError, parse, set_status

pytestmark = pytest.mark.req("R5-S7")

TEXT = """# Plan

| id | title | files | acceptance commands | status |
|---|---|---|---|---|
| T1 | First | `a.py` | `make one`; `make two` | done |
| T2 | Second \\| piped | `b.py` | `grep -c 'x\\|y' f` | open |

Text between.

| key | card path | status |
|---|---|---|
| k | p | open |

| id | title | plugin | acceptance commands | status |
|---|---|---|---|---|
| T3 | Third | p | `make three` | Open |
"""


def test_parser_reads_every_task_table_and_skips_other_tables() -> None:
    tasks = parse(TEXT)
    assert [t.id for t in tasks] == ["T1", "T2", "T3"]
    assert [t.status for t in tasks] == [DONE, OPEN, OPEN]


def test_parser_splits_commands_and_unescapes_pipes() -> None:
    tasks = {t.id: t for t in parse(TEXT)}
    assert tasks["T1"].commands == ("make one", "make two")
    assert tasks["T2"].commands == ("grep -c 'x|y' f",)
    assert tasks["T2"].title == "Second | piped"


def test_digest_ignores_the_status_cell() -> None:
    before = {t.id: t.digest for t in parse(TEXT)}
    after = {t.id: t.digest for t in parse(set_status(TEXT, "T2", DONE))}
    assert before == after


def test_digest_changes_with_the_commands() -> None:
    changed = TEXT.replace("make one", "make uno")
    assert parse(changed)[0].digest != parse(TEXT)[0].digest


def test_set_status_rewrites_only_that_row() -> None:
    new = set_status(TEXT, "T2", DONE)
    assert new.splitlines()[5].endswith("| done |")
    assert new.replace("| done |\n\nText", "| open |\n\nText") == TEXT
    assert TEXT.count("| open |") == 2


def test_set_status_keeps_crlf_line_ends() -> None:
    crlf = TEXT.replace("\n", "\r\n")
    assert set_status(crlf, "T2", DONE).count("\r\n") == crlf.count("\r\n")


def test_a_row_with_the_wrong_cell_count_names_the_row() -> None:
    bad = TEXT.replace("| `b.py` |", "| `b.py` | extra |")
    with pytest.raises(TaskError, match=r"row T2 .*line 6.*cells"):
        parse(bad)


def test_a_status_other_than_open_or_done_names_the_row() -> None:
    with pytest.raises(TaskError, match=r"row T2 .*status 'later'"):
        parse(TEXT.replace("| open |\n\nText", "| later |\n\nText"))


def test_a_duplicate_id_names_the_row() -> None:
    with pytest.raises(TaskError, match=r"row T1 .*twice"):
        parse(TEXT.replace("| T3 |", "| T1 |"))


def test_an_empty_id_is_bad_input() -> None:
    with pytest.raises(TaskError, match="empty id"):
        parse(TEXT.replace("| T3 |", "|  |"))


def test_unknown_id_in_set_status_is_bad_input() -> None:
    with pytest.raises(TaskError, match="T9"):
        set_status(TEXT, "T9", DONE)


def test_a_file_without_a_task_table_gives_no_tasks() -> None:
    assert parse("# Nothing\n\n| a | b |\n|---|---|\n| 1 | 2 |\n") == ()


def _cell(cell: str) -> tuple[str, ...]:
    text = f"| id | title | acceptance commands | status |\n|---|---|---|---|\n| T1 | One | {cell} | open |\n"
    return parse(text)[0].commands


def test_commands_are_the_code_spans_between_top_level_semicolons() -> None:
    assert _cell("`make a`; `grep -c 'x;y' f` ;`make b`") == ("make a", "grep -c 'x;y' f", "make b")


def test_a_code_span_inside_prose_is_not_a_command() -> None:
    assert _cell("`make test` passes in `src/`") == ()
    assert _cell("`make a`; `make b` passes") == ("make a",)
