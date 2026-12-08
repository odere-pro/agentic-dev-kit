"""European Health Data Space rules."""

from __future__ import annotations

from devkit_regcheck import checks as c
from devkit_regcheck.core import Rule

RULES = [
    Rule(
        "EHDS-01",
        "FHIR in via standard models",
        "Reg. 2025/327 Art 25-26, Annex II",
        c.needs_code("EHDS-01", "fhir.resources", "read FHIR with fhir.resources"),
        why="EHDS Reg. 2025/327 Art 25-26, Annex II: EHR data moves in the standard format",
        fix="Read FHIR data with fhir.resources",
    ),
    Rule(
        "EHDS-02",
        "Does not bypass the EHR logging component",
        "Annex II logging",
        question="Would the product write AuditEvent to the EHR log, not only its own file?",
        severity="high",
    ),
    Rule(
        "EHDS-03",
        "Does not widen access",
        "Art 3, 5",
        question="Does the feature only show data the user can already see?",
        severity="high",
    ),
]
