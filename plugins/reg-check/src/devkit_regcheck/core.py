"""Rule registry, findings and the runner. A rule is code-checked or review-only.

Statuses: PASS, FAIL (a critical or high violation found by code), WARN (a medium or low finding that a
person answers), REVIEW (a person or Claude must answer from the cited files), ANSWERED (a review rule with a
written answer), SKIP (nothing to check yet), ERROR (a check could not run; exit 2). Never "compliant".
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Literal

import yaml

from devkit_regcheck.config import Config

Status = Literal["PASS", "FAIL", "WARN", "REVIEW", "ANSWERED", "SKIP", "ERROR"]
SEVERITIES = ("critical", "high", "medium", "low")
FAIL_SEVERITIES = ("critical", "high")
DEFAULT_HUMAN = "Confirm with QA/RA."
REG_IDS = (
    "gdpr",
    "pdl",
    "mdr",
    "ai-act",
    "ehds",
    "nis2",
    "hslf-fs",
    "osl",
    "iec-62304",
    "iso-14971",
    "iec-62366",
    "owasp-llm",
)
ANSWER_ROW = re.compile(r"^\|\s*([A-Z0-9]+-\d+)\s*\|\s*(.+?)\s*\|", re.M)
MIN_ANSWER = 20


@dataclass(frozen=True)
class Finding:
    rule: str
    status: Status
    detail: str
    where: str = ""
    severity: str = ""
    why: str = ""
    fix: str = ""
    human: str = ""


@dataclass(frozen=True)
class Ctx:
    cfg: Config
    app: str
    declared: dict[str, object] = field(default_factory=dict)

    @property
    def root(self) -> Path:
        return self.cfg.root

    @property
    def app_dir(self) -> Path:
        return self.root / self.app

    @property
    def src(self) -> Path:
        return self.cfg.path("app_src", self.app) or self.app_dir / "src"

    @property
    def stage(self) -> str:
        return str(self.declared.get("stage", "build"))

    def has_code(self) -> bool:
        return self.src.is_dir() and any(self.src.rglob("*.py"))

    def building(self) -> bool:
        """True when app code exists and the app is past `stage: scaffold` in its regulations file."""
        return self.has_code() and self.stage != "scaffold"

    def rel(self, p: Path) -> str:
        return str(p.relative_to(self.root)) if p.is_relative_to(self.root) else str(p)


Check = Callable[[Ctx], list[Finding]]


@dataclass(frozen=True)
class Rule:
    """A rule with no `check` is review-only: a person or Claude answers `question` from the cited files.

    A code rule needs `why` (document and article) and `fix` (one action), or construction raises ValueError.
    """

    id: str
    title: str
    source: str
    check: Check | None = None
    question: str = ""
    severity: str = "high"
    why: str = ""
    fix: str = ""
    human: str = ""

    def __post_init__(self) -> None:
        if self.severity not in SEVERITIES:
            raise ValueError(f"{self.id}: severity must be one of {', '.join(SEVERITIES)}")
        if self.check is not None and not (self.why and self.fix):
            raise ValueError(f"{self.id}: a code rule needs why and fix")

    @property
    def blocks(self) -> bool:
        return self.severity in FAIL_SEVERITIES


def load_declared(cfg: Config, app: str) -> dict[str, object] | None:
    path = cfg.path("regulations", app)
    if path is None or not path.is_file():
        return None
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else None


def declared_ids(declared: dict[str, object] | None) -> list[str]:
    if not declared:
        return []
    regs = declared.get("regulations", [])
    return [str(r["id"]) for r in regs if isinstance(r, dict) and "id" in r] if isinstance(regs, list) else []


def answers(ctx: Ctx) -> dict[str, str]:
    """Rule id -> written answer, from the answers table (`| RULE-ID | answer | ... |`)."""
    path = ctx.cfg.path("answers", ctx.app)
    if path is None or not path.is_file():
        return {}
    return {rid: text for rid, text in ANSWER_ROW.findall(path.read_text(encoding="utf-8"))}


def _review(rule: Rule, ctx: Ctx, written: dict[str, str]) -> Finding:
    answer = written.get(rule.id, "")
    if len(answer) >= MIN_ANSWER:
        where = ctx.cfg.path("answers", ctx.app)
        return Finding(rule.id, "ANSWERED", rule.question or rule.title, ctx.rel(where) if where else "")
    return Finding(rule.id, "REVIEW", rule.question or rule.title, severity=rule.severity)


def _graded(rule: Rule, found: Finding) -> Finding:
    if found.status != "FAIL":
        return found
    status: Status = "FAIL" if rule.blocks else "WARN"
    human = "" if rule.blocks else rule.human or rule.question or DEFAULT_HUMAN
    return replace(found, status=status, severity=rule.severity, why=rule.why, fix=rule.fix, human=human)


def run_rules(rules: list[Rule], ctx: Ctx) -> list[Finding]:
    written = answers(ctx)
    out: list[Finding] = []
    for rule in rules:
        if rule.check is None:
            out.append(_review(rule, ctx, written))
            continue
        found = rule.check(ctx)
        out.extend([_graded(rule, f) for f in found] or [Finding(rule.id, "PASS", rule.title)])
    return out
