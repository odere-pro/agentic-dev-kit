"""MDR scope and device-software rules."""

from __future__ import annotations

from devkit_regcheck import checks as c
from devkit_regcheck.core import Ctx, Finding, Rule


def _purpose_is_negative(ctx: Ctx) -> list[Finding]:
    purpose = str(ctx.declared.get("intended_purpose", ""))
    if not purpose or ctx.declared.get("medical_purpose") is not False:
        return [
            Finding(
                "MDR-01",
                "FAIL",
                "intended_purpose missing or medical_purpose not false",
                ctx.cfg.text("regulations").format(app=ctx.app),
            )
        ]
    return []


def _no_clinical_advice(ctx: Ctx) -> list[Finding]:
    files = [p for p in ctx.app_dir.rglob("*.md") if "prompts" in p.relative_to(ctx.app_dir).parts or "@v" in p.name]
    files += list(c.py_files(ctx.src))
    out = []
    for p in files:
        for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if c.CLINICAL_ADVICE.search(line) and not any(
                w in line.lower() for w in ("not ", "never", "does not", "no ")
            ):
                out.append(
                    Finding(
                        "MDR-02",
                        "FAIL",
                        "clinical advice wording in a prompt or code",
                        f"{ctx.rel(p)}:{n}",
                    )
                )
    return out


RULES = [
    Rule(
        "MDR-01",
        "Intended purpose declared, medical_purpose false",
        "MDR Art 2(12), Annex VIII Rule 11",
        _purpose_is_negative,
        severity="critical",
        why="MDR Art 2(12), Annex VIII Rule 11: a medical purpose makes the software a device",
        fix="Declare an administrative intended purpose and set medical_purpose to false",
    ),
    Rule(
        "MDR-02",
        "No diagnosis, test or treatment advice in prompts or code",
        "MDCG 2019-11",
        _no_clinical_advice,
        severity="critical",
        why="MDCG 2019-11: advice on diagnosis, tests or treatment gives a medical purpose",
        fix="Reword the line to an administrative statement",
    ),
    Rule(
        "MDR-03",
        "Prompts versioned (SOUP under configuration control)",
        "IEC 62304 §8",
        c.prompts_versioned("MDR-03"),
        why="IEC 62304 §8: a prompt is part of the software and needs a version",
        fix="Rename the prompt file with an @vN suffix",
    ),
    Rule(
        "MDR-04",
        "Vigilance hand-off described where faults in a device may show",
        "MDR Art 87",
        question="If a finding may show a device fault, does the spec route it to QA/RA?",
        severity="high",
    ),
    Rule(
        "MDR-05",
        "Hazard -> control -> test",
        "ISO 14971",
        question="Is every hazard in the project's hazard list backed by a test or eval case in this app?",
        severity="high",
    ),
]
