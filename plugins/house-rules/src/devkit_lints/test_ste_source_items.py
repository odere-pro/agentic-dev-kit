"""False positives of the source checker: list items, RST code, TODO place, abbreviations and fences."""

from __future__ import annotations

import pytest

from devkit_lints import ste_check, ste_source

pytestmark = pytest.mark.req("HR-13")
WORDS = " ".join(["word"] * 9)


def _found(text: str, suffix: str) -> set[tuple[int, str]]:
    return {(f.line, f.kind) for f in ste_source.check_source(text, suffix)}


def test_jsdoc_tag_lines_are_separate_items() -> None:
    text = f"/**\n * Load the file\n * @param path {WORDS}\n * @param mode {WORDS}\n * @returns {WORDS}\n */\n"

    assert _found(text, "ts") == set()


def test_jsdoc_description_lines_still_join_into_one_sentence() -> None:
    text = "/**\n * " + " ".join(["word"] * 14) + "\n * " + " ".join(["word"] * 14) + ".\n */\n"

    assert _found(text, "ts") == {(2, "sentence-length")}


def test_lines_under_args_and_returns_headers_are_separate_items() -> None:
    text = f'"""Add.\n\nArgs:\n    a: {WORDS}\n    b (int): {WORDS}\n    c: {WORDS}\n\nReturns:\n    {WORDS}\n"""\n'

    assert _found(text, "py") == set()


def test_column_aligned_comment_lines_are_separate_items() -> None:
    text = "".join(f"# name{n}     the value of the field {n}\n" for n in range(6))

    assert _found(text, "py") == set()


def test_rst_double_backticks_are_code() -> None:
    assert _found('"""Use ``QZX`` and ``x = 1`` here."""\n', "py") == set()


def test_todo_is_checked_only_at_the_start_of_a_comment() -> None:
    text = '"""Return the TODO list of the user."""\n# TODO fix this\n# The TODO tag is in use.\n'

    assert _found(text, "py") == {(2, "todo-owner")}


def test_git_words_and_file_name_stems_are_known() -> None:
    text = (
        "# Amend HEAD only. Read the SHA of the commit.\n# Read AGENTS, SKILL and README files. Read GUIDE.md first.\n"
    )

    assert _found(text, "py") == set()


def test_open_parenthesis_alone_is_not_a_definition() -> None:
    assert _found("# Read the file (QZX here.\n", "py") == {(1, "undefined-abbreviation")}
    assert _found("# Read the queue job (QZX).\n", "py") == set()


@pytest.mark.parametrize("suffix", ["mjs", "cjs", "mts", "cts"])
def test_module_script_suffixes_use_slash_comments(suffix: str) -> None:
    assert _found("// You should read.\n", suffix) == {(1, "modal-verb")}


def test_prose_that_starts_with_a_keyword_is_checked() -> None:
    assert _found("// return the value. It should work.\n", "ts") == {(1, "modal-verb")}


def test_hash_inside_a_url_is_not_a_comment() -> None:
    assert _found("url: https://x.test/page#you-should-read\n", "yaml") == set()


def test_rule_line_and_fenced_code_in_comments_are_skipped() -> None:
    text = "# ---\n# You should read.\n# ```\n# It's code.\n# ```\n"

    assert _found(text, "py") == {(2, "modal-verb")}


def test_fenced_code_in_a_docstring_is_skipped() -> None:
    text = '"""Run it.\n\n```\nyou should not read this\n```\n"""\n'

    assert _found(text, "py") == set()


def test_markdown_double_backtick_code_span_is_code() -> None:
    assert ste_check.scan("Use ``a `QZX` b`` here.\n", "readme") == []


def test_rule_ids_are_not_abbreviations() -> None:
    assert ste_check.scan("Put the summary first (QZ-6.1).\n", "readme") == []


def test_block_comment_continuation_lines_are_not_trailing() -> None:
    text = "/*\n * You should read.\n */\n"

    assert _found(text, "ts") == {(2, "modal-verb")}
