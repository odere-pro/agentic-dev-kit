from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from devkit_lints import resolve_root
from devkit_lints.import_graph import (
    Module,
    calls,
    has_test,
    hook_closure,
    imports,
    loads_by_name,
    modules,
    resolve,
    script_mentions,
    tested_names,
)
from devkit_lints.python_only import call_hits, file_hits, form_hits, other_python_hits, own_names
from devkit_lints.settings import ConfigError, typed_table

STDLIB = frozenset(sys.stdlib_module_names)
UNSAFE = frozenset(
    {"socket", "ssl", "http", "ftplib", "smtplib", "poplib", "imaplib", "telnetlib", "xmlrpc", "ctypes", "pickle"}
    | {"marshal", "shelve", "urllib.request", "socketserver", "webbrowser", "runpy", "multiprocessing"}
)
DYNAMIC = frozenset({"eval", "exec", "compile", "__import__"})
HOOK_COMMAND = re.compile(r'python3 "\$\{CLAUDE_PLUGIN_ROOT\}/scripts/([a-z_][a-z0-9_]*)\.py"')
MAX_TIMEOUT = 10
DEFAULTS: dict[str, object] = {"imports_exempt": [], "shell_exempt": [], "bash_forms_exempt": []}


@dataclass(frozen=True)
class Finding:
    rel: str
    line: int
    code: str
    detail: str

    def text(self) -> str:
        return f"{self.rel}:{self.line}: {self.code} {self.detail}"


def _parse(mods: list[Module]) -> tuple[dict[Path, ast.Module], list[Finding]]:
    trees: dict[Path, ast.Module] = {}
    found: list[Finding] = []
    for m in mods:
        try:
            trees[m.path] = ast.parse(m.path.read_text(encoding="utf-8"), filename=m.rel)
        except (SyntaxError, UnicodeDecodeError) as exc:
            found.append(Finding(m.rel, getattr(exc, "lineno", 0) or 0, "IM-06", "module does not parse"))
        except OSError:
            found.append(Finding(m.rel, 0, "IM-06", "module cannot be read"))
    return trees, found


def _unsafe_root(name: str) -> str | None:
    return next((u for u in sorted(UNSAFE) if name == u or name.startswith(f"{u}.")), None)


def _module_findings(m: Module, tree: ast.Module, kit: frozenset[str], exempt: bool) -> list[Finding]:
    found: list[Finding] = []
    for item in imports(tree):
        top = item.name.split(".")[0]
        if top not in STDLIB and top not in kit and not exempt:
            found.append(
                Finding(
                    m.rel, item.line, "IM-01", f"imports '{top}', which is not in the standard library or this plugin"
                )
            )
        unsafe = _unsafe_root(item.name)
        if unsafe:
            found.append(Finding(m.rel, item.line, "IM-03", f"imports the network or unsafe module '{unsafe}'"))
    found += [Finding(m.rel, c.line, "IM-03", f"calls {c.name}()") for c in calls(tree, DYNAMIC)]
    return found


def _hook_entries(plugin_dir: Path, rel: str, by_script: dict[str, Module]) -> tuple[list[Module], list[Finding]]:
    try:
        data = json.loads((plugin_dir / "hooks/hooks.json").read_text(encoding="utf-8"))
        groups = [g for event in data["hooks"].values() for g in event]
        hooks = [h for g in groups for h in g["hooks"]]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return [], [Finding(rel, 1, "IM-04", "hooks.json does not parse as a hooks table")]
    entries: list[Module] = []
    found: list[Finding] = []
    for hook in hooks:
        match = HOOK_COMMAND.fullmatch(str(hook.get("command", ""))) if isinstance(hook, dict) else None
        if match is None:
            found.append(Finding(rel, 1, "IM-04", f"hook command is not a python3 script: {str(hook)[:80]}"))
            continue
        timeout = hook.get("timeout")
        if not isinstance(timeout, int) or isinstance(timeout, bool) or not 0 < timeout <= MAX_TIMEOUT:
            found.append(Finding(rel, 1, "IM-04", f"{match.group(1)}.py: timeout must be 1 to {MAX_TIMEOUT} seconds"))
        if match.group(1) not in by_script:
            found.append(Finding(rel, 1, "IM-04", f"scripts/{match.group(1)}.py does not exist"))
        else:
            entries.append(by_script[match.group(1)])
    return entries, found


def _hook_findings(
    root: Path, plugin: str, mods: list[Module], trees: dict[Path, ast.Module], kit: frozenset[str]
) -> list[Finding]:
    plugin_dir = root / "plugins" / plugin
    if not (plugin_dir / "hooks/hooks.json").is_file():
        return []
    own = [m for m in mods if m.plugin == plugin and not m.is_test]
    by_script = {m.name: m for m in own if m.path.parent.name == "scripts"}
    rel = (plugin_dir / "hooks/hooks.json").relative_to(root).as_posix()
    entries, found = _hook_entries(plugin_dir, rel, by_script)
    by_name = {m.name: m for m in mods if m.plugin == plugin}
    others = {m.name.split(".")[0] for m in mods if m.plugin != plugin} - {m.name.split(".")[0] for m in own}
    for m in hook_closure(entries, by_name, trees):
        found += [
            Finding(m.rel, item.line, "IM-02", f"hook code imports '{item.name.split('.')[0]}' from another plugin")
            for item in imports(trees[m.path])
            if item.name.split(".")[0] in others
        ]
        found += [
            Finding(m.rel, c.line, "IM-03", "hook code loads a module by name") for c in loads_by_name(trees[m.path])
        ]
        if m.is_test:
            found += _module_findings(m, trees[m.path], kit, False)
    return found


def _is_trivial(tree: ast.Module) -> bool:
    return all(
        isinstance(node, ast.Pass) or (isinstance(node, ast.ImportFrom) and node.module == "__future__")
        for node in tree.body
    )


def _test_findings(plugin: str, mods: list[Module], trees: dict[Path, ast.Module]) -> list[Finding]:
    tests = [m for m in mods if m.plugin == plugin and m.is_test and not m.is_support]
    known = {m.name for m in mods}
    names, mentions = tested_names(tests, trees, known), script_mentions(tests)
    return [
        Finding(m.rel, 1, "IM-05", f"module '{m.name}' has no test")
        for m in mods
        if m.plugin == plugin and not m.is_test and m.path in trees and not _is_trivial(trees[m.path])
        if not has_test(m, names, mentions)
    ]


def _exempt_findings(mods: list[Module], trees: dict[Path, ast.Module], exempt: frozenset[str]) -> list[Finding]:
    by_name = {m.name: m for m in mods if not m.is_test}
    return [
        Finding(m.rel, item.line, "IM-07", f"imports the exempt module '{target.name}', which needs a test tool")
        for m in mods
        if not m.is_test and m.rel not in exempt and m.path in trees
        for item in imports(trees[m.path])
        for target in resolve(item.name, by_name)
        if target.rel in exempt
    ]


def python_only(
    root: Path, mods: list[Module], trees: dict[Path, ast.Module], shell: frozenset[str], forms: frozenset[str]
) -> list[Finding]:
    hits = (
        file_hits(root, shell) + call_hits(mods, trees, shell) + other_python_hits(root, mods) + form_hits(root, forms)
    )
    return [Finding(h.rel, h.line, h.code, h.detail) for h in hits]


def scan(
    root: Path,
    exempt: frozenset[str] = frozenset(),
    shell_exempt: frozenset[str] = frozenset(),
    bash_exempt: frozenset[str] = frozenset(),
) -> list[Finding]:
    mods = modules(root)
    trees, found = _parse(mods)
    kit = frozenset(m.name.split(".")[0] for m in mods)
    for m in mods:
        if not m.is_test and m.path in trees:
            found += _module_findings(m, trees[m.path], own_names(mods, m.plugin), m.rel in exempt)
    for plugin in sorted({m.plugin for m in mods}):
        found += _hook_findings(root, plugin, mods, trees, kit) + _test_findings(plugin, mods, trees)
    found += _exempt_findings(mods, trees, exempt) + python_only(root, mods, trees, shell_exempt, bash_exempt)
    return sorted(set(found), key=lambda f: (f.rel, f.line, f.code, f.detail))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Plugin code uses the standard library only and no shell, hooks are python3 scripts, "
        "and each module has a test."
    )
    ap.add_argument("--root", type=Path, default=None)
    args = ap.parse_args(argv)
    root = resolve_root(args.root)
    try:
        table = typed_table(root, "lints", DEFAULTS)
    except ConfigError as exc:
        print(f"lint-imports: {exc}", file=sys.stderr)
        return 2
    lists = [frozenset(str(p) for p in table[key]) for key in ("imports_exempt", "shell_exempt", "bash_forms_exempt")]
    found = scan(root, *lists)
    for item in found:
        print(item.text())
    print(f"lint-imports: {len(found)} problems in {len(modules(root))} modules")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
