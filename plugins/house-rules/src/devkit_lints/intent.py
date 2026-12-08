"""Test intent report: per Must, its criteria, tests, the entry point each test calls and what it asserts.

Reads `[worklog] acceptance` (default `{app}/spec/acceptance.yaml`) and the tests of the app folder marked
`@pytest.mark.req`. Flags a test that asserts a call count or uses a private helper of the product code.
Writes `[evidence] intent` (default `{app}/docs/test-intent.md`). Prints counts, never test values.
Exit 0 on success, 2 on a missing file or a bad config.
"""

from __future__ import annotations

import argparse
import ast
import copy
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import yaml

from devkit_lints.intent_render import FLAG_CALL_COUNT, FLAG_PRIVATE, IntentRow, render
from devkit_lints.settings import EVIDENCE_DEFAULTS, WORKLOG_DEFAULTS, ConfigError, typed_table

EXIT_OK, EXIT_ERROR = 0, 2
MUST_ID = re.compile(r"^[A-Z]+-M(\d+)$")
SKIP_DIRS = {".venv", ".git", "node_modules", "out", "tmp", ".pytest_cache", "vendor", "__pycache__"}
CALL_COUNT_ATTRS = frozenset({"call_count", "called", "call_args", "call_args_list", "calls", "mock_calls"})
STRING_MASK = "<str>"


@dataclass(frozen=True)
class ModuleContext:
    product: frozenset[str]
    functions: dict[str, ast.FunctionDef]
    module_ids: frozenset[str]


class MaskStrings(ast.NodeTransformer):
    def visit_Constant(self, node: ast.Constant) -> ast.Constant:
        if isinstance(node.value, str | bytes):
            return ast.copy_location(ast.Constant(STRING_MASK), node)
        return node


def is_private(name: str) -> bool:
    return len(name) > 1 and name.startswith("_") and not (name.startswith("__") and name.endswith("__"))


def is_local_module(module: str, level: int, path: Path, root: Path) -> bool:
    if level:
        return True
    top = module.split(".")[0]
    if top in sys.stdlib_module_names:
        return False
    bases = [p for p in path.parents if p == root or root in p.parents] + list(root.glob("*/src"))
    return any((b / top).is_dir() or (b / f"{top}.py").is_file() for b in bases)


def is_setup_module(module: str) -> bool:
    last = module.split(".")[-1]
    return last.startswith("test") or last == "conftest"


def product_names(tree: ast.Module, path: Path, root: Path) -> frozenset[str]:
    names: set[str] = set()
    for node in tree.body:
        if isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if is_local_module(module, node.level, path, root) and not is_setup_module(module):
                names.update((a.asname or a.name) for a in node.names)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if is_local_module(alias.name, 0, path, root) and not is_setup_module(alias.name):
                    names.add(alias.asname or alias.name.split(".")[0])
    return frozenset(names)


def req_ids_of(node: ast.expr) -> set[str]:
    if isinstance(node, ast.List | ast.Tuple):
        return set().union(*(req_ids_of(item) for item in node.elts)) if node.elts else set()
    if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "req"):
        return set()
    if node.args and isinstance(node.args[0], ast.Constant):
        return {str(node.args[0].value)}
    return set()


def decorator_ids(node: ast.FunctionDef | ast.ClassDef) -> set[str]:
    return set().union(*(req_ids_of(d) for d in node.decorator_list)) if node.decorator_list else set()


def module_mark_ids(tree: ast.Module) -> frozenset[str]:
    found: set[str] = set()
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "pytestmark" for t in node.targets):
            found |= req_ids_of(node.value)
    return frozenset(found)


def root_name(node: ast.expr) -> str | None:
    while isinstance(node, ast.Attribute | ast.Call | ast.Subscript):
        node = node.func if isinstance(node, ast.Call) else node.value
    return node.id if isinstance(node, ast.Name) else None


def dotted(node: ast.expr) -> str:
    parts: list[str] = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if not isinstance(node, ast.Name):
        return ""
    return ".".join([node.id, *reversed(parts)])


def reachable(func: ast.FunctionDef, ctx: ModuleContext) -> list[ast.FunctionDef]:
    seen: dict[str, ast.FunctionDef] = {}
    pending = [func]
    while pending:
        current = pending.pop()
        wanted = {a.arg for a in current.args.args}
        wanted |= {root_name(n.func) or "" for n in ast.walk(current) if isinstance(n, ast.Call)}
        for name in sorted(wanted & ctx.functions.keys() - seen.keys()):
            seen[name] = ctx.functions[name]
            pending.append(ctx.functions[name])
    return [func, *seen.values()]


def entry_points(funcs: list[ast.FunctionDef], ctx: ModuleContext) -> tuple[str, ...]:
    names: dict[str, None] = {}
    for func in funcs:
        for node in ast.walk(func):
            if isinstance(node, ast.Call) and root_name(node.func) in ctx.product and dotted(node.func):
                names[dotted(node.func)] = None
    return tuple(names)


def flags_of(funcs: list[ast.FunctionDef], ctx: ModuleContext) -> tuple[str, ...]:
    counts = privates = False
    for func in funcs:
        for node in ast.walk(func):
            if isinstance(node, ast.Attribute):
                counts |= node.attr in CALL_COUNT_ATTRS or (node.attr.startswith("assert_") and "call" in node.attr)
                privates |= is_private(node.attr)
            elif isinstance(node, ast.Name):
                privates |= node.id in ctx.product and is_private(node.id)
    return tuple(flag for flag, hit in ((FLAG_CALL_COUNT, counts), (FLAG_PRIVATE, privates)) if hit)


def masked_asserts(func: ast.FunctionDef) -> tuple[str, ...]:
    shown: list[str] = []
    for node in ast.walk(func):
        if isinstance(node, ast.Assert):
            text = ast.unparse(MaskStrings().visit(copy.deepcopy(node.test)))
        elif isinstance(node, ast.With) and any(raises_of(item) for item in node.items):
            text = "raises " + ", ".join(filter(None, (raises_of(item) for item in node.items)))
        else:
            continue
        shown.append(" ".join(text.split()))
    return tuple(shown)


def raises_of(item: ast.withitem) -> str:
    expr = item.context_expr
    if isinstance(expr, ast.Call) and dotted(expr.func).endswith("raises") and expr.args:
        return dotted(expr.args[0]) or STRING_MASK
    return ""


def row_for(
    func: ast.FunctionDef, name: str, ids: frozenset[str] | set[str], path: str, ctx: ModuleContext
) -> IntentRow:
    funcs = reachable(func, ctx)
    return IntentRow(frozenset(ids), path, name, entry_points(funcs, ctx), masked_asserts(func), flags_of(funcs, ctx))


def rows_in_file(path: Path, root: Path) -> list[IntentRow]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    ctx = ModuleContext(product_names(tree, path, root), functions, module_mark_ids(tree))
    rel = path.relative_to(root).as_posix()
    rows: list[IntentRow] = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test"):
            rows.append(row_for(node, node.name, ctx.module_ids | decorator_ids(node), rel, ctx))
        elif isinstance(node, ast.ClassDef) and node.name.startswith("Test"):
            base_ids = ctx.module_ids | decorator_ids(node)
            for method in (m for m in node.body if isinstance(m, ast.FunctionDef) and m.name.startswith("test")):
                rows.append(row_for(method, f"{node.name}.{method.name}", base_ids | decorator_ids(method), rel, ctx))
    return [row for row in rows if row.req_ids]


def collect_rows(root: Path, app: str) -> list[IntentRow]:
    rows: list[IntentRow] = []
    base = root / app
    for path in sorted(base.rglob("test_*.py")) if base.is_dir() else []:
        if not SKIP_DIRS & set(path.relative_to(root).parts):
            rows.extend(rows_in_file(path, root))
    return rows


def load_musts(path: Path) -> list[dict[str, str]]:
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    musts = [r for r in raw.get("requirements", []) if MUST_ID.match(str(r.get("id", "")))]
    return sorted(musts, key=lambda r: int(MUST_ID.match(r["id"]).group(1)))  # type: ignore[union-attr]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", required=True)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    root: Path = args.root
    try:
        spec = root / typed_table(root, "worklog", WORKLOG_DEFAULTS)["acceptance"].replace("{app}", args.app)
        page = typed_table(root, "evidence", EVIDENCE_DEFAULTS)["intent"].replace("{app}", args.app)
    except ConfigError as exc:
        sys.stderr.write(f"test-intent: {exc}\n")
        return EXIT_ERROR
    if not spec.is_file():
        sys.stderr.write(f"test-intent: {spec} not found\n")
        return EXIT_ERROR
    musts, rows = load_musts(spec), collect_rows(root, args.app)
    out = args.out or root / page
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(args.app, musts, rows), encoding="utf-8")
    covered = sum(1 for m in musts if any(m["id"] in r.req_ids for r in rows))
    sys.stdout.write(f"test-intent: {len(musts)} musts, {covered} with a test, {len(rows)} tests read -> {out}\n")
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
