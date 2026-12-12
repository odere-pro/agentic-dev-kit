"""Render each regulation skill and the `reg-router` skill from the rule registry and the router table.

The skill tables and the code never drift.

`python -m devkit_regcheck.skills --write` rewrites `skills/<id>/SKILL.md`. A test fails when a file on
disk differs from the rendered text. `references/rules.md` stays hand-written; the linter checks its ids.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path
from string import Template

from devkit_regcheck.router import TABLE
from devkit_regcheck.rules import REGISTRY

SKILLS = Path(__file__).resolve().parents[2] / "skills"
TEMPLATE = Path(__file__).with_name("skill.md.tmpl")
ROUTER_TEMPLATE = Path(__file__).with_name("router.md.tmpl")
ROUTER = "reg-router"


@dataclass(frozen=True)
class Meta:
    title: str
    triggers: str
    tools: tuple[str, ...] = ()
    domain: str = ""


META = {
    "gdpr": Meta(
        "GDPR",
        "code, data, prompts, logs, traces, config or specs that touch personal or special category data, "
        "a model call, an endpoint, a log line, synthetic data, or a release with real data",
    ),
    "pdl": Meta(
        "Swedish patient data rules",
        "code or specs that read patient records, write audit or access logs, define who can see what, "
        "or store prompts and traces of patient text",
        domain="medical",
    ),
    "mdr": Meta(
        "MDR scope and device-software standards",
        "the intended purpose, prompts, output wording, UI text, any feature that could suggest a diagnosis, "
        "test, urgency or treatment, prompt or model versions, hazard lists, or alerts about faults in clinical data",
        domain="medical",
    ),
    "ai-act": Meta(
        "EU AI Act",
        "AI output shown to people, labels on AI findings, human oversight, logging of AI use, eval sets and "
        "thresholds, model choice and heritage, or user-facing limits",
        (
            "`uv run python -m devkit_regcheck.ai_inventory` checks the AI inventory page: one row per model "
            "chain with its owner role, and every gateway call site. Add `--write` to refresh the page.",
        ),
    ),
    "ehds": Meta(
        "European Health Data Space",
        "FHIR reading, parsing or writing, EHR integration, EHR logging, "
        "or who can access record data through the feature",
        domain="medical",
    ),
    "nis2": Meta(
        "NIS2 / Swedish Cybersecurity Act",
        "fallbacks and outages, secrets and keys, suppliers (models, endpoints, packages), incident alerts, "
        "or the hand-off from an alert to the incident process",
    ),
    "hslf-fs": Meta(
        "HSLF-FS 2016:40 audit and access log rules",
        "audit lines, access logs, who read which record, the fields of an audit event, or how an audit call "
        "is written around a read",
        domain="medical",
    ),
    "osl": Meta(
        "Swedish secrecy law (OSL)",
        "traces, error and exception messages, or logs that could carry record or note text, "
        "or suppliers that see record text",
        domain="medical",
    ),
    "iec-62304": Meta(
        "IEC 62304 software life cycle",
        "model ids, model tags such as latest, model chains, dependency or lock files, "
        "prompt file names and versions, or software safety class",
        domain="medical",
    ),
    "iso-14971": Meta(
        "ISO 14971 risk management",
        "hazard lists, risk controls, the tests that prove a control, when a hazard list is done, "
        "or a change to a model or prompt that could add a hazard",
        domain="medical",
    ),
    "iec-62366": Meta(
        "IEC 62366-1 usability",
        "the output schema, what the user sees next to an AI finding, UI wording, status labels, or user tests",
        domain="medical",
    ),
    "owasp-llm": Meta(
        "OWASP Top 10 for LLM applications",
        "model calls, tools or functions given to a model, output schemas, prompt files, injection test cases, "
        "or keys near prompts",
    ),
}


def _tools(meta: Meta) -> str:
    return "## Tools\n\n" + "\n".join(f"- {t}" for t in meta.tools) + "\n\n" if meta.tools else ""


def _scope(meta: Meta) -> str:
    if not meta.domain:
        return ""
    return (
        f"For the {meta.domain} domain only: clinical, patient, health record or device software, "
        f"or a profile with `domain: {meta.domain}`. Not for other apps. "
    )


def render(reg: str) -> str:
    meta, rules = META[reg], REGISTRY[reg]
    desc = (
        f"The {meta.title} rules {rules[0].id} to {rules[-1].id} for this repo. {_scope(meta)}"
        "Use this skill first, before you read files or answer, when the user asks if a change or plan is fine, "
        f"allowed, safe or a problem, or what must happen, and it touches {meta.triggers}. "
        f"Also use it before you finish such a change, and for any question about {meta.title}. "
        "Cite its rule IDs in the answer. It reports PASS, FAIL, WARN or REVIEW per rule with file and line, "
        "and never claims compliance."
    )
    table = "\n".join(f"| {r.id} | {r.title} | {r.severity} | {'code' if r.check else 'review'} |" for r in rules)
    code = ", ".join(r.id for r in rules if r.check) or "none"
    review = ", ".join(r.id for r in rules if not r.check) or "none"
    first = rules[0].id
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(
        reg=reg,
        title=meta.title,
        desc=desc,
        table=table,
        code=code,
        review=review,
        tools=_tools(meta),
        first=first,
        first_title=rules[0].title,
    )


def render_router() -> str:
    lines = []
    for row in TABLE:
        title = META[row.doc].title if row.label == row.doc else "GDPR processor and transfer rules"
        gate = ("domain",) if row.domain else ()
        lines.append(f"| {row.label} | {title} | {', '.join((*gate, *row.reads, *row.then))} |")
    return Template(ROUTER_TEMPLATE.read_text(encoding="utf-8")).substitute(table="\n".join(lines))


def stale_regs() -> list[str]:
    return [reg for reg in REGISTRY if (SKILLS / reg / "SKILL.md").read_text(encoding="utf-8") != render(reg)]


def stale() -> list[str]:
    path = SKILLS / ROUTER / "SKILL.md"
    drift = path.read_text(encoding="utf-8") != render_router() if path.is_file() else True
    return [*stale_regs(), *([ROUTER] if drift else [])]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true", help="rewrite the SKILL.md files")
    args = ap.parse_args(argv)
    if args.write:
        for reg in REGISTRY:
            (SKILLS / reg / "SKILL.md").write_text(render(reg), encoding="utf-8")
        (SKILLS / ROUTER).mkdir(exist_ok=True)
        (SKILLS / ROUTER / "SKILL.md").write_text(render_router(), encoding="utf-8")
    drift = stale()
    print(f"reg skills: {len(drift)} out of date{': ' + ', '.join(drift) if drift else ''}")
    return 1 if drift else 0


if __name__ == "__main__":
    sys.exit(main())
