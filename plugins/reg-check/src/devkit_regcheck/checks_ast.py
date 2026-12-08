"""AST checks. Each factory returns a check for one rule id."""

from __future__ import annotations

import ast
import re
from collections.abc import Callable, Iterator
from pathlib import Path

from devkit_regcheck import checks as c
from devkit_regcheck.core import Check, Ctx, Finding

STATUS_WORDS = re.compile(r"\b(approved|compliant)\b", re.I)
TOOL_KEYWORDS = frozenset({"tools", "functions", "tool_choice"})
DOC_HOLDERS = (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)


def trees(ctx: Ctx) -> Iterator[tuple[Path, ast.Module]]:
    """Parsed app and code-dir files, tests left out. A file that does not parse is skipped."""
    for base in c.code_bases(ctx):
        for p in c.py_files(base):
            try:
                yield p, ast.parse(p.read_text(encoding="utf-8"))
            except (SyntaxError, UnicodeDecodeError):
                continue


def callee(call: ast.Call) -> str:
    func = call.func
    return func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else ""


def scan(rule: str, msg: str, hit: Callable[[ast.AST], bool]) -> Check:
    """FAIL at each node of app code for which ``hit`` is true."""

    def check(ctx: Ctx) -> list[Finding]:
        return [
            Finding(rule, "FAIL", msg, f"{ctx.rel(p)}:{node.lineno}")
            for p, tree in trees(ctx)
            for node in ast.walk(tree)
            if hasattr(node, "lineno") and hit(node)
        ]

    return check


def no_tool_arguments(rule: str) -> Check:
    def hit(node: ast.AST) -> bool:
        return isinstance(node, ast.Call) and any(k.arg in TOOL_KEYWORDS for k in node.keywords)

    return scan(rule, "model call passes tools, functions or tool_choice", hit)


def no_variable_in_raise_message(rule: str) -> Check:
    def hit(node: ast.AST) -> bool:
        if not (isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call)):
            return False
        return any(isinstance(n, ast.FormattedValue) for arg in node.exc.args for n in ast.walk(arg))

    return scan(rule, "raise message holds a variable in an f-string", hit)


def _docstrings(tree: ast.Module) -> set[int]:
    found = set()
    for node in ast.walk(tree):
        first = node.body[0] if isinstance(node, DOC_HOLDERS) and node.body else None
        if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
            found.add(id(first.value))
    return found


def no_status_claims(rule: str) -> Check:
    def check(ctx: Ctx) -> list[Finding]:
        out = []
        for p, tree in trees(ctx):
            skip = _docstrings(tree)
            for node in ast.walk(tree):
                if (
                    isinstance(node, ast.Constant)
                    and isinstance(node.value, str)
                    and id(node) not in skip
                    and STATUS_WORDS.search(node.value)
                ):
                    where = f"{ctx.rel(p)}:{node.lineno}"
                    out.append(Finding(rule, "FAIL", "string claims approved or compliant", where))
        return out

    return check


def audit_call_in_finally(rule: str) -> Check:
    def check(ctx: Ctx) -> list[Finding]:
        if not ctx.building():
            return [Finding(rule, "SKIP", "no app code yet: the audit call sits in a finally block")]
        name = ctx.cfg.text("audit_call")
        out = []
        for p, tree in trees(ctx):
            safe = {
                id(n) for t in ast.walk(tree) if isinstance(t, ast.Try) for stmt in t.finalbody for n in ast.walk(stmt)
            }
            out += [
                Finding(rule, "FAIL", f"{name} call is not in a finally block", f"{ctx.rel(p)}:{n.lineno}")
                for n in ast.walk(tree)
                if isinstance(n, ast.Call) and callee(n) == name and id(n) not in safe
            ]
        return out

    return check
