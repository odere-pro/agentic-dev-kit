"""HSLF-FS 2016:40 rules: what the audit log must hold and when it is written."""

from __future__ import annotations

import re

from devkit_regcheck import checks as c
from devkit_regcheck import checks_ast as ast_checks
from devkit_regcheck.core import Ctx, Finding, Rule

MODEL_FIELD = re.compile(r"^model(_|$)")


def _fields_written(ctx: Ctx) -> list[Finding]:
    names, audit = ctx.cfg.strings("audit_fields"), ctx.cfg.path("audit")
    if not names:
        return [c.key_unset("HSLF-01", "audit_fields")]
    if audit is None:
        return [c.key_unset("HSLF-01", "audit")]
    text = c.code_text(audit) if audit.is_file() else ""
    return [
        Finding("HSLF-01", "FAIL", f"audit code does not write field {n}", ctx.rel(audit))
        for n in names
        if not re.search(rf"\b{re.escape(n)}\b", text)
    ]


def _model_in_fields(ctx: Ctx) -> list[Finding]:
    names = ctx.cfg.strings("audit_fields")
    if not names:
        return [c.key_unset("HSLF-03", "audit_fields")]
    if any(MODEL_FIELD.match(n) for n in names):
        return []
    return [Finding("HSLF-03", "FAIL", "audit_fields has no field for the model that answered", "devkit.toml")]


RULES = [
    Rule(
        "HSLF-01",
        "Audit code writes each configured audit field",
        "HSLF-FS 2016:40 4 kap",
        _fields_written,
        why="HSLF-FS 2016:40 4 kap: the access log must hold the fields the region uses for follow-up",
        fix="Add each name in audit_fields to the audit event and write it on each call",
    ),
    Rule(
        "HSLF-02",
        "The audit call sits in a finally block",
        "HSLF-FS 2016:40 4 kap",
        ast_checks.audit_call_in_finally("HSLF-02"),
        why="HSLF-FS 2016:40 4 kap: a read that fails half way must still leave its log line",
        fix="Move the audit call into a finally block of the function that reads the record",
    ),
    Rule(
        "HSLF-03",
        "Audit fields include the model that answered",
        "HSLF-FS 2016:40 4 kap, AI output as record input",
        _model_in_fields,
        why="HSLF-FS 2016:40 4 kap: follow-up needs to show which system produced each output",
        fix="Add a model_id field to audit_fields and to the audit event",
    ),
    Rule(
        "HSLF-04",
        "Log follow-up has an owner and a rhythm",
        "HSLF-FS 2016:40 4 kap",
        question="Who reviews the audit log, how often, and where is that written down? Cite the runbook.",
        severity="medium",
    ),
    Rule(
        "HSLF-05",
        "Audit lines are kept for the stated period",
        "HSLF-FS 2016:40 4 kap",
        question="How long are audit lines kept, and who sets the period? Cite the config or the policy.",
        severity="low",
    ),
]
