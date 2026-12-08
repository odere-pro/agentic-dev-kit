"""Swedish patient data rules (PDL, HSLF-FS audit fields)."""

from __future__ import annotations

from devkit_regcheck import checks as c
from devkit_regcheck.core import Rule

RULES = [
    Rule(
        "PDL-01",
        "Audit line per check that reads patient data",
        "PDL 4 kap 3 §, HSLF-FS 2016:40 4 kap",
        c.needs_code("PDL-01", "AuditWriter", "every patient read writes an AuditEvent"),
        why="PDL 4 kap 3 §: each read of patient data must leave a trace for log follow-up",
        fix="Call AuditWriter on each patient read",
    ),
    Rule(
        "PDL-02",
        "Audit fields allow log follow-up (user, subject_ref)",
        "HSLF-FS 2016:40 4 kap 9 §",
        c.audit_is_content_free("PDL-02"),
        why="HSLF-FS 2016:40 4 kap 9 §: the log must show who read which record",
        fix="Add user and subject_ref to the audit event and drop free text",
    ),
    Rule(
        "PDL-03",
        "Prompts and traces stay confidential",
        "OSL 25 kap",
        c.no_content_in_traces("PDL-03"),
        why="OSL 25 kap: patient text in a trace breaks health-care secrecy",
        fix="Set include_content to False in the tracing setup",
    ),
    Rule(
        "PDL-04",
        "Access follows the user's care relationship",
        "PDL 4 kap 1 §",
        question="Does any read use a service account or widen what the user can see?",
        severity="high",
    ),
]
