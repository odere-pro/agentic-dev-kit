from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path

SUPPORT_PARTS = frozenset({"tests", "fixtures", "evals"})
IGNORE_PARTS = frozenset({"out", ".venv", "__pycache__", "node_modules", "mutants"})
SKIP_PARTS = SUPPORT_PARTS | IGNORE_PARTS


@dataclass(frozen=True)
class Module:
    plugin: str
    path: Path
    rel: str
    name: str
    is_test: bool
    is_support: bool = False


@dataclass(frozen=True)
class Imported:
    name: str
    line: int


def is_test_file(path: Path) -> bool:
    name = path.name
    return name.startswith("test_") or name.endswith("_test.py") or name == "conftest.py"


def _module_name(plugin_dir: Path, path: Path) -> str | None:
    rel = path.relative_to(plugin_dir).parts
    if rel[0] not in {"scripts", "src"} or len(rel) < 2:
        return None
    parts = [*rel[1:-1], *([] if path.stem == "__init__" else [path.stem])]
    return ".".join(parts) or None


def modules(root: Path) -> list[Module]:
    found: list[Module] = []
    for plugin_dir in sorted(p for p in (root / "plugins").glob("*") if p.is_dir()):
        for path in sorted(plugin_dir.rglob("*.py")):
            rel_parts = path.relative_to(plugin_dir).parts
            if IGNORE_PARTS & set(rel_parts[:-1]):
                continue
            support = bool(SUPPORT_PARTS & set(rel_parts[:-1]))
            name = _module_name(plugin_dir, path)
            if name is not None:
                rel = path.relative_to(root).as_posix()
                found.append(Module(plugin_dir.name, path, rel, name, support or is_test_file(path), support))
    return found


def _from_names(node: ast.ImportFrom) -> list[str]:
    if node.level or not node.module:
        return []
    return [node.module, *(f"{node.module}.{a.name}" for a in node.names if a.name != "*")]


def imports(tree: ast.Module) -> list[Imported]:
    found: list[Imported] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found += [Imported(a.name, node.lineno) for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            found += [Imported(name, node.lineno) for name in _from_names(node)]
    return found


def calls(tree: ast.Module, names: frozenset[str]) -> list[Imported]:
    return [
        Imported(node.func.id, node.lineno)
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in names
    ]


def loads_by_name(tree: ast.Module) -> list[Imported]:
    found: list[Imported] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        name = func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else ""
        if name == "import_module":
            found.append(Imported(name, node.lineno))
    return found


def resolve(name: str, by_name: dict[str, Module]) -> list[Module]:
    parts = name.split(".")
    return [by_name[".".join(parts[:i])] for i in range(1, len(parts) + 1) if ".".join(parts[:i]) in by_name]


def hook_closure(entries: list[Module], by_name: dict[str, Module], trees: dict[Path, ast.Module]) -> list[Module]:
    seen: dict[Path, Module] = {}
    todo = list(entries)
    while todo:
        module = todo.pop()
        if module.path in seen or module.path not in trees:
            continue
        seen[module.path] = module
        for item in imports(trees[module.path]):
            todo += [m for m in resolve(item.name, by_name) if m.plugin == module.plugin]
    return sorted(seen.values(), key=lambda m: m.rel)


def _targets(tree: ast.Module, known: set[str]) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            subs = {f"{node.module}.{a.name}" for a in node.names}
            names |= subs if subs <= known else {node.module, *(s for s in subs if s in known)}
    return names


def tested_names(tests: list[Module], trees: dict[Path, ast.Module], known: set[str]) -> set[str]:
    names: set[str] = set()
    for test in tests:
        names.add(test.path.stem.removeprefix("test_").removesuffix("_test"))
        if test.path in trees:
            names |= _targets(trees[test.path], known)
    return names


def script_mentions(tests: list[Module]) -> str:
    return "\n".join(t.path.read_text(encoding="utf-8") for t in tests if t.path.suffix == ".py")


def has_test(module: Module, names: set[str], mentions: str) -> bool:
    short = module.name.rsplit(".", 1)[-1]
    if module.path.name == "__init__.py":
        return module.name in names
    return module.name in names or short in names or f"{module.path.name}" in mentions
