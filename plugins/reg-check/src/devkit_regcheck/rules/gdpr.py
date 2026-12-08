"""GDPR rules. IDs are stable; the skill cites them."""

from __future__ import annotations

from devkit_privacy import scan as pii_scan
from devkit_regcheck import chains
from devkit_regcheck import checks as c
from devkit_regcheck.core import Ctx, Finding, Rule


def _pii_outside_synthetic(ctx: Ctx) -> list[Finding]:
    return [
        Finding("GDPR-02", "FAIL", f"{kind} outside synthetic data", f"{f}:{n}")
        for f, n, kind in pii_scan.scan(ctx.root)
    ]


RULES = [
    Rule(
        "GDPR-01",
        "Regulations declared, each with a skill and requirements",
        "Art 5(2) accountability",
        c.declared("GDPR-01"),
        why="GDPR Art 5(2): you must show which rules apply and who meets them",
        fix="List each regulation in the regulations file with a requirement that meets it",
    ),
    Rule(
        "GDPR-02",
        "No PII outside synthetic data",
        "Art 5(1)(c), Art 9",
        _pii_outside_synthetic,
        severity="critical",
        why="GDPR Art 5(1)(c), Art 9: health and identity data need a legal basis",
        fix="Move the value into synthetic data or replace it with a fake value",
    ),
    Rule(
        "GDPR-03",
        "Gateway refuses unmasked PII",
        "Art 25, 32",
        c.gateway_refuses_pii("GDPR-03"),
        severity="critical",
        why="GDPR Art 25, 32: data protection by design needs a masking step before each model call",
        fix="Make the gateway client call the PII finder and raise on a match",
    ),
    Rule(
        "GDPR-04",
        "Traces hold no content",
        "Art 5(1)(c), 32",
        c.no_content_in_traces("GDPR-04"),
        severity="critical",
        why="GDPR Art 5(1)(c), 32: a trace with content stores personal data without need",
        fix="Set include_content to False in the tracing setup",
    ),
    Rule(
        "GDPR-05",
        "Audit lines are content-free",
        "Art 5(1)(c)",
        c.audit_is_content_free("GDPR-05"),
        why="GDPR Art 5(1)(c): an audit line needs ids and counts, not text",
        fix="Remove the free-text field from the audit event",
    ),
    Rule(
        "GDPR-06",
        "Endpoints on the allowlist; OpenRouter zdr + no data collection",
        "Art 28, 44",
        c.endpoints_policy("GDPR-06"),
        why="GDPR Art 28, 44: each processor and each transfer abroad needs a basis",
        fix="Add the host to allowed_hosts or remove the call; set zdr and deny data collection",
    ),
    Rule(
        "GDPR-07",
        "No free text in log calls",
        "Art 5(1)(f)",
        c.no_free_text_logging("GDPR-07"),
        why="GDPR Art 5(1)(f): logs must not hold personal text",
        fix="Log an id or a count instead of the text",
    ),
    Rule(
        "GDPR-08",
        "Human decides",
        "Art 22",
        question="Can any output act without a person (send, reject, page)? Cite the code path.",
        severity="critical",
    ),
    Rule(
        "GDPR-09",
        "DPIA before real data",
        "Art 35",
        question="Is real data planned? If yes, is a DPIA named as a release gate in the product spec?",
        severity="high",
    ),
    Rule(
        "GDPR-10",
        "Every model call goes through the gateway",
        "Art 25, 28, 32",
        c.model_calls_outside_gateway("GDPR-10"),
        severity="critical",
        why="GDPR Art 25, 28, 32: the gateway is the one place that masks and checks endpoints",
        fix="Route the model call through the gateway client",
    ),
    Rule(
        "GDPR-11",
        "Each cloud route of a chain is zero-retention and denies data collection",
        "Art 28, 44",
        chains.over_members("GDPR-11", chains.retention_policy),
        severity="critical",
        why="GDPR Art 28, 44: a cloud model in a chain sends text to a processor that must not keep or reuse it",
        fix="Set provider zdr: true and data_collection: deny on each cloud route of the chain",
    ),
    Rule(
        "GDPR-12",
        "Each route of a chain is on the allowed hosts",
        "Art 28, 44",
        chains.on_allowlist("GDPR-12"),
        why="GDPR Art 28, 44: each host that gets text needs an approved processor and a transfer basis",
        fix="Add the host to allowed_hosts or change the route",
    ),
]
