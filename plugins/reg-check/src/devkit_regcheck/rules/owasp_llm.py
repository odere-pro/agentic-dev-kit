"""OWASP Top 10 for LLM Applications 2025 rules (OWASP Foundation, CC BY-SA 4.0)."""

from __future__ import annotations

import re

from devkit_regcheck import checks as c
from devkit_regcheck import checks_ast as ast_checks
from devkit_regcheck.core import Ctx, Finding, Rule
from devkit_regcheck.rules.nis2 import KEY

FORBID = re.compile(r"extra\s*=\s*[\"']forbid[\"']|additionalProperties[\"']?\s*:\s*false", re.I)
INJECTION_TAG = re.compile(r"^\s*tags\s*:.*\binjection\b", re.M)
EVAL_SUFFIXES = {".md", ".yaml", ".yml", ".json", ".txt"}


def _schema_forbids_extra(ctx: Ctx) -> list[Finding]:
    path = c.schema_path(ctx, "OWASP-02")
    if isinstance(path, Finding):
        return [path]
    if FORBID.search(c.schema_text(path)):
        return []
    return [Finding("OWASP-02", "FAIL", "schema does not forbid extra fields", ctx.rel(path))]


def _has_injection_case(ctx: Ctx) -> list[Finding]:
    folder = ctx.cfg.path("eval_dir", ctx.app)
    files = [p for p in folder.rglob("*") if p.suffix in EVAL_SUFFIXES] if folder and folder.is_dir() else []
    if any(INJECTION_TAG.search(p.read_text(encoding="utf-8", errors="ignore")) for p in files):
        return []
    where = ctx.rel(folder) if folder else "devkit.toml"
    return [Finding("OWASP-03", "FAIL", "no eval case has the tag injection", where)]


def _no_key_in_prompts(ctx: Ctx) -> list[Finding]:
    return c.grep(ctx, "OWASP-04", iter(c.prompt_files(ctx)), KEY, "key-shaped string in a prompt file")


RULES = [
    Rule(
        "OWASP-01",
        "No tools in a model call",
        "OWASP LLM06 Excessive Agency",
        ast_checks.no_tool_arguments("OWASP-01"),
        severity="critical",
        why="OWASP LLM06 Excessive Agency: a model with tools can act on injected text",
        fix="Remove tools, functions and tool_choice from the call; let code act on the closed answer",
    ),
    Rule(
        "OWASP-02",
        "Output schema forbids extra fields",
        "OWASP LLM05 Improper Output Handling",
        _schema_forbids_extra,
        why="OWASP LLM05 Improper Output Handling: an open schema lets unplanned fields reach the code",
        fix='Set extra="forbid" on the output schema',
    ),
    Rule(
        "OWASP-03",
        "One eval case has the tag injection",
        "OWASP LLM01 Prompt Injection",
        _has_injection_case,
        why="OWASP LLM01 Prompt Injection: a defence with no test case is not shown to work",
        fix="Add an eval case with the tag injection that carries an instruction in the input",
    ),
    Rule(
        "OWASP-04",
        "No key-shaped string in a prompt file",
        "OWASP LLM07 System Prompt Leakage",
        _no_key_in_prompts,
        severity="critical",
        why="OWASP LLM07 System Prompt Leakage: a prompt can be read back, so a key in it leaks",
        fix="Remove the key from the prompt, read it from the environment, and rotate it",
    ),
    Rule(
        "OWASP-05",
        "Model output is checked before it is used",
        "OWASP LLM05 Improper Output Handling",
        question="Which code checks each model answer before a screen or a record uses it? Cite file:line.",
        severity="medium",
    ),
    Rule(
        "OWASP-06",
        "Input limits stop runaway use",
        "OWASP LLM10 Unbounded Consumption",
        question="Where are input size and call count limited? Cite file:line.",
        severity="low",
    ),
]
