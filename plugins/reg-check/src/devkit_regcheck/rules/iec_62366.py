"""IEC 62366-1 rules: what the user sees and how it is worded (paraphrase; confirm with QA/RA)."""

from __future__ import annotations

import re

from devkit_regcheck import checks as c
from devkit_regcheck import checks_ast as ast_checks
from devkit_regcheck.core import Ctx, Finding, Rule

REQUIRED_FIELDS = ("evidence", "source")


def _schema_has_evidence(ctx: Ctx) -> list[Finding]:
    path = c.schema_path(ctx, "IEC62366-01")
    if isinstance(path, Finding):
        return [path]
    text = c.schema_text(path)
    return [
        Finding("IEC62366-01", "FAIL", f"output schema has no {name} field", ctx.rel(path))
        for name in REQUIRED_FIELDS
        if not re.search(rf"\b{name}\b", text)
    ]


RULES = [
    Rule(
        "IEC62366-01",
        "Output schema has evidence and source fields",
        "IEC 62366-1 5.5",
        _schema_has_evidence,
        why="IEC 62366-1 5.5: the user must see why the tool says it and where it comes from",
        fix="Add evidence and source fields to the output schema",
    ),
    Rule(
        "IEC62366-02",
        "No approved or compliant claim in app code",
        "IEC 62366-1 5.5",
        ast_checks.no_status_claims("IEC62366-02"),
        why="IEC 62366-1 5.5: a status word on screen reads as a decision the tool may not make",
        fix="Show the finding and its evidence; leave the decision wording to the person",
    ),
    Rule(
        "IEC62366-03",
        "Use scenarios are tested with users",
        "IEC 62366-1 5.7, 5.9",
        question="Which users tried the output screen, and where is the result recorded? Cite the file.",
        severity="medium",
    ),
    Rule(
        "IEC62366-04",
        "Known use errors are listed",
        "IEC 62366-1 5.3",
        question="Which wrong uses of the screen are known (for example, trust without a check)? Cite the list.",
        severity="low",
    ),
]
