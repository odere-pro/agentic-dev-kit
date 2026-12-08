"""NIS2 / Swedish Cybersecurity Act rules."""

from __future__ import annotations

import re

from devkit_regcheck import checks as c
from devkit_regcheck.core import Ctx, Finding, Rule

KEY = re.compile(r"\b(sk-or-v1-[0-9a-f]{20,}|sk-ant-[A-Za-z0-9-]{20,}|sk-[A-Za-z0-9]{32,})\b")


def _no_secrets(ctx: Ctx) -> list[Finding]:
    files = (p for base in (*c.code_bases(ctx), *ctx.cfg.paths("secret_dirs")) for p in c.py_files(base, tests=True))
    return c.grep(ctx, "NIS2-02", files, KEY, "API key in code")


RULES = [
    Rule(
        "NIS2-01",
        "Fallback when the model is down",
        "Cybersäkerhetslagen 2025:1506, risk measures",
        c.needs_code("NIS2-01", "degraded", "a degraded path exists"),
        why="Cybersäkerhetslagen 2025:1506: a service must keep a safe mode when a supplier fails",
        fix="Add a degraded path that runs when the model call fails",
    ),
    Rule(
        "NIS2-02",
        "No secrets in code",
        "risk measures: access control",
        _no_secrets,
        severity="critical",
        why="NIS2 risk measures, access control: a key in code leaks with the repo",
        fix="Move the key to an environment variable and rotate it",
    ),
    Rule(
        "NIS2-03",
        "Suppliers controlled (models, endpoints)",
        "supply chain security",
        c.endpoints_policy("NIS2-03"),
        why="NIS2 supply chain security: each supplier endpoint must be known and approved",
        fix="Add the host to allowed_hosts or remove the call",
    ),
    Rule(
        "NIS2-04",
        "Incident hand-off is human-confirmed",
        "incident reporting",
        question="Is there a confirmed path from an alert to the incident process, or an outage runbook?",
        severity="high",
    ),
]
