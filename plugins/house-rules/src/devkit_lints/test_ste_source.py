from __future__ import annotations

from pathlib import Path

import pytest

from devkit_lints import ste_rules, ste_source

FIXTURES = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "ste"
LONG_COMMENT = "# " + " ".join(["word"] * 22) + "."


def _found(text: str, suffix: str, profile: str = "code-comment") -> set[tuple[int, str]]:
    return {(f.line, f.kind) for f in ste_source.check_source(text, suffix, profile)}


@pytest.mark.req("HR-13")
def test_faults_py_reports_each_fault_on_its_own_line() -> None:
    found = {(f.line, f.kind) for f in ste_source.check_source(FIXTURES / "faults.py", ".py")}

    assert found == {
        (3, "modal-verb"),
        (4, "contraction"),
        (8, "latin-abbreviation"),
        (10, "modal-verb"),
        (12, "todo-owner"),
        (16, "undefined-abbreviation"),
    }


@pytest.mark.req("HR-13")
def test_faults_ts_reports_each_fault_on_its_own_line() -> None:
    found = {(f.line, f.kind) for f in ste_source.check_source(FIXTURES / "faults.ts", "ts")}

    assert found == {
        (1, "modal-verb"),
        (2, "contraction"),
        (4, "latin-abbreviation"),
        (9, "todo-owner"),
    }


@pytest.mark.req("HR-13")
def test_clean_py_has_no_findings() -> None:
    assert ste_source.check_source(FIXTURES / "clean.py", ".py") == []


@pytest.mark.req("HR-13")
def test_todo_owner_finding_cites_rule_sd_10_10() -> None:
    [finding] = ste_source.check_source("# TODO fix this\n", "py")

    assert (finding.kind, finding.rule) == ("todo-owner", "SD-10.10")


@pytest.mark.req("HR-13")
def test_rules_hold_the_commit_message_rule_sd_10_7() -> None:
    assert ste_rules.RULES["commit-message"] == "SD-10.7"


@pytest.mark.req("HR-13")
def test_todo_with_owner_or_ticket_is_clean() -> None:
    assert _found("# TODO(alice) use a cache.\n# FIXME(#12) drop it.\n", "py") == set()


@pytest.mark.req("HR-13")
def test_hack_and_xxx_are_known_abbreviations() -> None:
    assert _found("# HACK keep this.\n# XXX keep that.\n", "py") == set()


@pytest.mark.req("HR-13")
def test_python_commented_out_code_is_skipped() -> None:
    text = "# x = compute(1)\n# if x > 2:\n#     print(x)\n# import os\n"

    assert _found(text, "py") == set()


@pytest.mark.req("HR-13")
def test_python_prose_that_looks_like_a_word_is_checked() -> None:
    assert _found("# You should wait.\n", "py") == {(1, "modal-verb")}


@pytest.mark.req("HR-13")
def test_python_doctest_lines_and_output_are_skipped() -> None:
    text = '"""Add.\n\n>>> f(1)\nYou should see this\n... more\n\nThe value may change.\n"""\n'

    assert _found(text, "py") == {(7, "modal-verb")}


@pytest.mark.req("HR-13")
def test_python_docstring_section_headers_are_skipped() -> None:
    text = '"""Add.\n\nArgs:\n    a: The value.\n\nReturns:\n    The sum.\n"""\n'

    assert _found(text, "py") == set()


@pytest.mark.req("HR-13")
def test_python_param_prefix_is_removed_before_the_check() -> None:
    text = 'def f(a):\n    """Add.\n\n    :param a: The value may change.\n    """\n'

    assert _found(text, "py") == {(4, "modal-verb")}


@pytest.mark.req("HR-13")
def test_python_shebang_directives_and_license_lines_are_skipped() -> None:
    text = "#!/usr/bin/env python3\n# noqa: E501\n# SPDX-License-Identifier: MIT\n# Copyright 2026 It's Co.\nx = 1\n"

    assert _found(text, "py") == set()


@pytest.mark.req("HR-13")
def test_python_hash_inside_a_string_is_not_a_comment() -> None:
    assert _found('x = "You should not # read this"\n', "py") == set()


@pytest.mark.req("HR-13")
def test_python_source_that_does_not_parse_raises() -> None:
    with pytest.raises(ValueError, match="cannot parse"):
        ste_source.check_source("def (:\n# You should stop.\n", "py")


@pytest.mark.req("HR-13")
def test_slash_block_comment_is_checked_without_the_leading_star() -> None:
    text = "/**\n * You should read this.\n */\nconst a = 1;\n"

    assert _found(text, "ts") == {(2, "modal-verb")}


@pytest.mark.req("HR-13")
def test_slash_trailing_comment_inside_quotes_is_not_a_comment() -> None:
    assert _found('const u = "a // You should not"; \n', "js") == set()


@pytest.mark.req("HR-13")
def test_slash_trailing_comment_after_balanced_quotes_is_checked() -> None:
    assert _found('const u = "a"; // It\'s here\n', "js") == {(1, "contraction")}


@pytest.mark.req("HR-13")
def test_slash_commented_out_code_and_directives_are_skipped() -> None:
    text = "// foo(bar);\n// eslint-disable-next-line\n// @ts-ignore\n// }\n"

    assert _found(text, "ts") == set()


@pytest.mark.req("HR-13")
def test_hash_languages_skip_the_shebang_and_check_comments() -> None:
    assert _found("#!/bin/sh\n# You should quit.\necho hi\n", "sh") == {(2, "modal-verb")}


@pytest.mark.req("HR-13")
def test_dash_languages_check_double_dash_comments() -> None:
    assert _found("SELECT 1; -- It's one\n", "sql") == {(1, "contraction")}


@pytest.mark.req("HR-13")
def test_each_listed_suffix_is_supported_with_or_without_the_dot() -> None:
    for suffix in ("py", ".py", ".GO", "rs", "yml", "lua", "hs"):
        assert ste_source.check_source("x\n", suffix) == []
    assert {"py", "ts", "go", "sh", "sql"} <= ste_source.SUPPORTED_SUFFIXES


@pytest.mark.req("HR-13")
def test_unsupported_suffix_raises_a_value_error() -> None:
    with pytest.raises(ValueError, match="unsupported"):
        ste_source.check_source("x", ".md")


@pytest.mark.req("HR-13")
def test_profile_changes_the_sentence_limit() -> None:
    assert _found(LONG_COMMENT + "\n", "py") == set()
    assert _found(LONG_COMMENT + "\n", "py", "error-message") == {(1, "sentence-length")}


@pytest.mark.req("HR-13")
def test_wrapped_comment_lines_form_one_sentence() -> None:
    text = "# " + " ".join(["word"] * 14) + "\n# " + " ".join(["word"] * 14) + ".\n"

    assert _found(text, "py") == {(1, "sentence-length")}


@pytest.mark.req("HR-13")
def test_glossary_terms_are_not_flagged_as_undefined() -> None:
    findings = ste_source.check_source("# Use the QZX table.\n", "py", glossary=["QZX"])

    assert findings == []


@pytest.mark.req("HR-13")
def test_findings_in_a_comment_block_keep_their_own_lines() -> None:
    text = "x = 1\n# The cache holds the last value.\n# It should expire.\n# Callers may reset it.\n"

    assert _found(text, ".py") == {(3, "modal-verb"), (4, "modal-verb")}


@pytest.mark.req("HR-13")
def test_findings_in_a_docstring_keep_their_own_lines() -> None:
    text = 'def f():\n    """Return one.\n\n    It should work.\n    It can\'t fail.\n    """\n'

    assert _found(text, ".py") == {(4, "modal-verb"), (5, "contraction")}


@pytest.mark.req("HR-13")
def test_multi_line_licence_header_is_skipped() -> None:
    text = (
        "# Licensed under the Apache License.\n# you may not use this file except in compliance.\n"
        "# You may obtain a copy of the License.\n#\n# It should work.\nx = 1\n"
    )

    assert _found(text, ".py") == {(5, "modal-verb")}


@pytest.mark.req("HR-13")
def test_python_syntax_error_raises_value_error() -> None:
    with pytest.raises(ValueError, match="cannot parse Python"):
        ste_source.check_source("def (:\n", ".py")
