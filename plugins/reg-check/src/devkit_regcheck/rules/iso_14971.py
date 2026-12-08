"""ISO 14971 rules: each hazard has a control and a test (paraphrase; confirm with QA/RA)."""

from __future__ import annotations

import re

from devkit_regcheck import checks as c
from devkit_regcheck.core import Ctx, Finding, Rule


def _hazards_complete(ctx: Ctx) -> list[Finding]:
    rows = ctx.cfg.tables("hazards")
    if not rows:
        return [c.key_unset("ISO14971-01", "hazards")]
    out = []
    for n, row in enumerate(rows, 1):
        name = str(row.get("id") or f"row {n}")
        out += [
            Finding("ISO14971-01", "FAIL", f"hazard {name} has no {key}", "devkit.toml")
            for key in ("control", "test")
            if not row.get(key)
        ]
    return out


def _named_tests_exist(ctx: Ctx) -> list[Finding]:
    rows = [r for r in ctx.cfg.tables("hazards") if r.get("test")]
    text = "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in c.iter_tests(ctx))
    return [
        Finding("ISO14971-02", "FAIL", f"hazard {r.get('id')}: test {r['test']} not found", "devkit.toml")
        for r in rows
        if not re.search(rf"^\s*def {re.escape(str(r['test']))}\(", text, re.M)
    ]


RULES = [
    Rule(
        "ISO14971-01",
        "Each hazard has a control and a test",
        "ISO 14971 6.2",
        _hazards_complete,
        why="ISO 14971 6.2: a risk control must be implemented and its effect verified",
        fix="Add a control and a test name to the hazard row in the regcheck table",
    ),
    Rule(
        "ISO14971-02",
        "Each named test exists",
        "ISO 14971 6.2",
        _named_tests_exist,
        why="ISO 14971 6.2: a control with no running test has no verified effect",
        fix="Write the test, or correct the test name in the hazard row",
    ),
    Rule(
        "ISO14971-03",
        "Residual risk is judged by a person",
        "ISO 14971 6.3, 7",
        question="Who accepted the residual risk of each hazard, and where is that recorded? Cite the file.",
        severity="medium",
    ),
    Rule(
        "ISO14971-04",
        "Hazard list is reviewed after a model change",
        "ISO 14971 10",
        question="Is the hazard list reviewed when a model or prompt changes? Cite the step.",
        severity="low",
    ),
]
