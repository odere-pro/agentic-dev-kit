"""Offentlighets- och sekretesslagen (OSL 2009:400) rules: health-care secrecy in code paths."""

from __future__ import annotations

from devkit_regcheck import checks as c
from devkit_regcheck import checks_ast as ast_checks
from devkit_regcheck.core import Rule

RULES = [
    Rule(
        "OSL-01",
        "Traces hold no content",
        "OSL 25 kap 1 §",
        c.no_content_in_traces("OSL-01"),
        severity="critical",
        why="OSL 25 kap 1 §: patient text in a trace is data under health-care secrecy",
        fix="Set include_content to False in the tracing setup",
    ),
    Rule(
        "OSL-02",
        "No variable in the message of a raise",
        "OSL 25 kap 1 §",
        ast_checks.no_variable_in_raise_message("OSL-02"),
        why="OSL 25 kap 1 §: an error message travels to logs and screens, so it must not carry record text",
        fix="Raise with a fixed message and put the id or code in a separate field",
    ),
    Rule(
        "OSL-03",
        "Secrecy holds across suppliers",
        "OSL 25 kap, 10 kap 2 §",
        question="Does each supplier that sees record text sit under a duty of secrecy? Cite the contract or the DPA.",
        severity="medium",
    ),
]
