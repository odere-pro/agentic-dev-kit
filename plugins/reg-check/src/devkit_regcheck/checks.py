from __future__ import annotations

import io
import re
import tokenize
from collections.abc import Callable, Iterator
from pathlib import Path

from devkit_regcheck.core import REG_IDS, Check, Ctx, Finding, declared_ids

SKIP_DIRS = {
    ".claude",
    ".venv",
    ".git",
    "node_modules",
    "__pycache__",
    "out",
    "tmp",
    ".mypy_cache",
    ".ruff_cache",
    "vendor",
}
SKILLS_DIR = Path(__file__).resolve().parents[2] / "skills"
PROVIDER_IMPORT = re.compile(r"^\s*(?:from|import)\s+(openai|anthropic|ollama|litellm|pydantic_ai\.providers)\b", re.M)
INCLUDE_CONTENT_TRUE = re.compile(r"include_content\s*=\s*True")
URL_RE = re.compile(r"https?://([A-Za-z0-9.-]+)")
CLINICAL_ADVICE = re.compile(
    r"\b(diagnos\w*|recommend\w*\s+(?:a\s+)?(?:test|treatment)\w*|suggest\w*\s+(?:a\s+)?(?:test|treatment|diagnos)\w*|urgency|prioriti[sz]e\s+patients?)\b",
    re.I,
)
LOG_TEXT = re.compile(
    r"\b(?:log\w*|logger)\.(?:debug|info|warning|error|exception)\(\s*f?[\"'].*\{(?:text|body|referral|ticket|note|content|prompt)\b",
    re.I,
)


def walk(base: Path, pattern: str) -> Iterator[Path]:
    if not base.is_dir():
        return
    yield from (p for p in base.rglob(pattern) if not SKIP_DIRS & set(p.relative_to(base).parts))


def py_files(base: Path, *, tests: bool = False) -> Iterator[Path]:
    yield from (p for p in walk(base, "*.py") if tests or not _is_test(p))


def _is_test(p: Path) -> bool:
    return p.name.startswith("test_") or p.name.endswith("_test.py")


def code_text(p: Path) -> str:
    try:
        toks = list(tokenize.generate_tokens(io.StringIO(p.read_text(encoding="utf-8")).readline))
    except (tokenize.TokenError, SyntaxError, UnicodeDecodeError):
        return ""
    toks = [t for t in toks if t.type not in (tokenize.COMMENT, tokenize.NL)]
    stmt_start = (tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.ENCODING)
    stmt_end = (tokenize.NEWLINE, tokenize.ENDMARKER)
    keep = [
        t.string
        for i, t in enumerate(toks)
        if not (
            t.type == tokenize.STRING
            and (i == 0 or toks[i - 1].type in stmt_start)
            and (i + 1 == len(toks) or toks[i + 1].type in stmt_end)
        )
    ]
    return "".join(keep)


def requirements_text(ctx: Ctx) -> str:
    reqs = ctx.cfg.path("requirements", ctx.app)
    return reqs.read_text(encoding="utf-8") if reqs and reqs.is_file() else ""


def iter_tests(ctx: Ctx) -> Iterator[Path]:
    return (p for base in code_bases(ctx) for p in py_files(base, tests=True) if _is_test(p))


def has_test(ctx: Ctx, req: str) -> bool:
    mark = re.compile(rf"""req\(\s*["']{re.escape(req)}["']""")
    return any(mark.search(p.read_text(encoding="utf-8", errors="ignore")) for p in iter_tests(ctx))


def prompt_files(ctx: Ctx) -> list[Path]:
    return sorted(p for p in walk(ctx.app_dir, "*.md") if "prompts" in p.parent.relative_to(ctx.app_dir).parts)


def prompts_versioned(rule: str) -> Check:
    def check(ctx: Ctx) -> list[Finding]:
        return [
            Finding(rule, "FAIL", "prompt file without @vN in its name", ctx.rel(p))
            for p in prompt_files(ctx)
            if "@v" not in p.name
        ]

    return check


def code_bases(ctx: Ctx) -> list[Path]:
    return [ctx.app_dir, *ctx.cfg.paths("code_dirs")]


def grep(ctx: Ctx, rule: str, files: Iterator[Path], pattern: re.Pattern[str], msg: str) -> list[Finding]:
    out = []
    for p in files:
        for n, line in enumerate(p.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            if pattern.search(line):
                out.append(Finding(rule, "FAIL", msg, f"{ctx.rel(p)}:{n}"))
    return out


def key_unset(rule: str, key: str) -> Finding:
    return Finding(rule, "FAIL", f"set [regcheck] {key} in devkit.toml", "devkit.toml")


def schema_path(ctx: Ctx, rule: str) -> Path | Finding:
    raw = ctx.cfg.text("output_schema")
    if not raw:
        return key_unset(rule, "output_schema")
    path = ctx.root / raw
    return path if path.is_file() else Finding(rule, "FAIL", f"schema file {raw} does not exist", raw)


def schema_text(path: Path) -> str:
    return code_text(path) if path.suffix == ".py" else path.read_text(encoding="utf-8")


def _configured(ctx: Ctx, rule: str, key: str) -> Path | Finding:
    path = ctx.cfg.path(key)
    if path is None:
        return Finding(rule, "FAIL", f"set [regcheck] {key} in devkit.toml", "devkit.toml")
    return path


def declared(rule: str) -> Check:
    def check(ctx: Ctx) -> list[Finding]:
        ids = declared_ids(ctx.declared)
        where = ctx.cfg.text("regulations").format(app=ctx.app)
        if not ids:
            return [Finding(rule, "FAIL", "no regulations declared", where)]
        out = []
        for rid in ids:
            if rid not in REG_IDS:
                out.append(Finding(rule, "FAIL", f"unknown regulation id {rid}", where))
            elif SKILLS_DIR.is_dir() and not (SKILLS_DIR / rid / "SKILL.md").is_file():
                out.append(Finding(rule, "FAIL", f"no skill for declared regulation {rid}"))
        text = requirements_text(ctx)
        regs = ctx.declared.get("regulations", [])
        for reg in regs if isinstance(regs, list) else []:
            for req in reg.get("met_by", []):
                if f"| {req} |" not in text:
                    out.append(Finding(rule, "FAIL", f"{reg['id']}: met_by {req} not in requirements"))
        return out

    return check


def model_calls_outside_gateway(rule: str) -> Check:
    def check(ctx: Ctx) -> list[Finding]:
        gateway = ctx.cfg.path("gateway_factory")
        files = (p for base in code_bases(ctx) for p in py_files(base) if p != gateway)
        return grep(ctx, rule, files, PROVIDER_IMPORT, "model provider imported outside the gateway")

    return check


def no_content_in_traces(rule: str) -> Check:
    def check(ctx: Ctx) -> list[Finding]:
        files = (p for base in code_bases(ctx) for p in py_files(base))
        found = grep(ctx, rule, files, INCLUDE_CONTENT_TRUE, "traces include prompt content")
        tracing = _configured(ctx, rule, "tracing")
        if isinstance(tracing, Finding):
            return [*found, tracing]
        if not tracing.is_file() or "include_content=False" not in code_text(tracing):
            found.append(Finding(rule, "FAIL", "tracing does not set include_content=False", ctx.rel(tracing)))
        return found

    return check


def _models_file(ctx: Ctx, rule: str) -> list[Finding]:
    problem = ctx.loader_problem
    return [Finding(rule, problem.status, problem.detail, ctx.rel(problem.where))] if problem else []


def endpoints_policy(rule: str) -> Check:
    def check(ctx: Ctx) -> list[Finding]:
        out = _models_file(ctx, rule)
        allowed = ctx.cfg.hosts()
        for p in py_files(ctx.app_dir):
            for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
                out += [
                    Finding(rule, "FAIL", f"endpoint {host} not on allowlist", f"{ctx.rel(p)}:{n}")
                    for host in URL_RE.findall(line)
                    if host not in allowed
                ]
        return out

    return check


def no_free_text_logging(rule: str) -> Check:
    def check(ctx: Ctx) -> list[Finding]:
        files = (p for base in code_bases(ctx) for p in py_files(base))
        return grep(ctx, rule, files, LOG_TEXT, "free text in a log call")

    return check


def gateway_refuses_pii(rule: str) -> Check:
    def check(ctx: Ctx) -> list[Finding]:
        client = _configured(ctx, rule, "gateway_client")
        if isinstance(client, Finding):
            return [client]
        text = code_text(client) if client.is_file() else ""
        if "find_pii(" not in text or "PiiRefusedError" not in text:
            return [Finding(rule, "FAIL", "gateway does not refuse unmasked PII", ctx.rel(client))]
        return []

    return check


def audit_is_content_free(rule: str) -> Check:
    def check(ctx: Ctx) -> list[Finding]:
        audit = _configured(ctx, rule, "audit")
        if isinstance(audit, Finding):
            return [audit]
        text = code_text(audit) if audit.is_file() else ""
        if 'extra="forbid"' not in text or "StringConstraints(pattern=" not in text:
            return [Finding(rule, "FAIL", "AuditEvent must forbid extra fields and free text", ctx.rel(audit))]
        return []

    return check


def _tied_to_unbuilt(ctx: Ctx, rule: str, msg: str) -> Finding | None:
    tied = ctx.declared.get("built_by")
    req = tied.get(rule) if isinstance(tied, dict) else None
    if req is None:
        return None
    if f"| {req} |" not in requirements_text(ctx):
        return Finding(rule, "FAIL", f"built_by names {req}, which is not in requirements")
    return None if has_test(ctx, str(req)) else Finding(rule, "SKIP", f"not built yet: {req}: {msg}")


def needs_code(rule: str, needle: str, msg: str) -> Check:
    return _needs(rule, lambda _ctx: needle, msg)


def needs_audit_call(rule: str, msg: str) -> Check:
    found = _needs(rule, lambda ctx: ctx.cfg.text("audit_call"), msg)

    def check(ctx: Ctx) -> list[Finding]:
        if ctx.building() and not ctx.cfg.text("audit_call"):
            return [Finding(rule, "FAIL", "set [regcheck] audit_call in devkit.toml", "devkit.toml")]
        return found(ctx)

    return check


def _needs(rule: str, needle_for: Callable[[Ctx], str], msg: str) -> Check:
    def check(ctx: Ctx) -> list[Finding]:
        if not ctx.building():
            why = "stage scaffold" if ctx.has_code() else "no app code yet"
            return [Finding(rule, "SKIP", f"{why}: {msg}")]
        tied = _tied_to_unbuilt(ctx, rule, msg)
        if tied:
            return [tied]
        needle = needle_for(ctx)
        if any(needle in code_text(p) for p in py_files(ctx.src)):
            return []
        return [Finding(rule, "FAIL", msg, ctx.rel(ctx.src))]

    return check
