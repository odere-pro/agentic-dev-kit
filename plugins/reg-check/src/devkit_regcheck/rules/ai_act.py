"""EU AI Act rules."""

from __future__ import annotations

from devkit_regcheck import checks as c
from devkit_regcheck.core import Ctx, Finding, Rule


def _limits_stated(ctx: Ctx) -> list[Finding]:
    readme = ctx.cfg.path("readme", ctx.app)
    text = readme.read_text(encoding="utf-8").lower() if readme and readme.is_file() else ""
    return (
        []
        if ("does not" in text or "not a medical device" in text)
        else [
            Finding(
                "AIA-06",
                "FAIL",
                "README must say what the tool does not do",
                ctx.cfg.text("readme").format(app=ctx.app),
            )
        ]
    )


def _eval_exists(ctx: Ctx) -> list[Finding]:
    if not ctx.building():
        return [Finding("AIA-03", "SKIP", "not building yet: eval thresholds required once the build starts")]
    evals = ctx.cfg.path("eval_dir", ctx.app) or ctx.app_dir / "eval"
    ok = (evals / "thresholds.yaml").is_file() and (evals / "cases.yaml").is_file()
    return (
        [] if ok else [Finding("AIA-03", "FAIL", "eval/cases.yaml and eval/thresholds.yaml required", ctx.rel(evals))]
    )


RULES = [
    Rule(
        "AIA-01",
        "AI output is labelled as AI",
        "Art 50",
        c.needs_code("AIA-01", '"ai"', "findings carry source='ai'"),
        why="AI Act Art 50: people must know when text comes from an AI system",
        fix="Set source to 'ai' on each finding that a model produced",
    ),
    Rule(
        "AIA-02",
        "Human oversight: no automatic action",
        "Art 14 (if high-risk), Art 26",
        question="Is every action (send, page, notify) behind a person's confirm?",
        severity="high",
    ),
    Rule(
        "AIA-03",
        "Eval set and thresholds exist",
        "Art 15 accuracy",
        _eval_exists,
        why="AI Act Art 15: accuracy needs a measure and a threshold",
        fix="Add eval/cases.yaml and eval/thresholds.yaml",
    ),
    Rule(
        "AIA-04",
        "Use is logged",
        "Art 12, 19",
        c.needs_code("AIA-04", "AuditWriter", "each AI use writes an AuditEvent"),
        why="AI Act Art 12, 19: each use of the system needs a log record",
        fix="Call AuditWriter on each model call",
    ),
    Rule(
        "AIA-05",
        "Model heritage documented",
        "Art 53 (GPAI info), Art 13",
        c.endpoints_policy("AIA-05"),
        why="AI Act Art 53, 13: you must know where each model comes from",
        fix="Record the origin of each model in the model list",
    ),
    Rule(
        "AIA-06",
        "Limits stated for users (AI literacy)",
        "Art 4",
        _limits_stated,
        severity="medium",
        why="AI Act Art 4: users need to know what the tool does not do",
        fix="Add a 'does not' section to the README",
        human="Is the limit text clear enough for a first-time user?",
    ),
]
