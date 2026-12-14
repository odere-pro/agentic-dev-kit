from __future__ import annotations

import ast
import re
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from devkit_lints.import_graph import IGNORE_PARTS, Module, imports, is_test_file

STDLIB = frozenset(sys.stdlib_module_names)
SHELL_SUFFIXES = frozenset({".sh", ".bash", ".zsh", ".ps1", ".bat", ".cmd"})
FIXTURE_PARTS = frozenset({"fixtures", "fixture"})
PYTHON_SHEBANG = re.compile(r"#!\s*(?:/usr/bin/env\s+(?:-S\s+)?)?(?:/\S*/)?python3(?:\.[0-9]+)?(?:\s|$)")
SHELLS = frozenset({"bash", "sh", "zsh", "dash", "ksh", "fish", "pwsh", "powershell", "cmd", "cmd.exe"})
RUNNERS = frozenset({"run", "call", "check_call", "check_output", "Popen"})
ALWAYS_SHELL = frozenset({"getoutput", "getstatusoutput"})
OS_SHELL = frozenset({"system", "popen"})
BASH_FORMS = (
    "python3 ",
    "PYTHONPATH=* python3 ",
    "uv run python ",
    "make ",
    "git status",
    "git diff",
    "git log",
    "git show",
)
BASH_FORM = re.compile(r"Bash\(([^)]*)\)")
TOOL_KEYS = ("allowed-tools", "tools")


@dataclass(frozen=True)
class Hit:
    rel: str
    line: int
    code: str
    detail: str


def _skipped(parts: tuple[str, ...]) -> bool:
    folders = set(parts[:-1])
    return bool(folders & IGNORE_PARTS or folders & FIXTURE_PARTS) or any(p.startswith(".") for p in parts[:-1])


def plugin_files(root: Path) -> Iterator[tuple[str, Path]]:
    for path in sorted((root / "plugins").rglob("*")):
        parts = path.relative_to(root / "plugins").parts
        if path.is_file() and not _skipped(parts):
            yield path.relative_to(root).as_posix(), path


def _first_line(path: Path) -> bytes:
    try:
        with path.open("rb") as handle:
            return handle.readline(200)
    except OSError:
        return b""


def file_hits(root: Path, exempt: frozenset[str]) -> list[Hit]:
    out = []
    for rel, path in plugin_files(root):
        if rel in exempt:
            continue
        if path.suffix in SHELL_SUFFIXES:
            out.append(Hit(rel, 1, "IM-08", f"a shell script ({path.suffix}) in a plugin"))
            continue
        line = _first_line(path).decode("utf-8", "replace").rstrip("\n")
        if line.startswith("#!") and not PYTHON_SHEBANG.match(line):
            out.append(Hit(rel, 1, "IM-08", "a shebang that is not python3"))
    return out


def _os_names(tree: ast.Module) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module in ("os", "subprocess"):
            names |= {a.asname or a.name for a in node.names if a.name in OS_SHELL | RUNNERS | ALWAYS_SHELL}
    return names


def _call_name(node: ast.Call, bare: set[str]) -> str:
    func = node.func
    if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
        return f"{func.value.id}.{func.attr}"
    if isinstance(func, ast.Name) and func.id in bare:
        return func.id
    return ""


def _first_argv(node: ast.Call) -> str:
    first = node.args[0] if node.args else None
    items = first.elts if isinstance(first, ast.List | ast.Tuple) else []
    head = items[0] if items else None
    return head.value if isinstance(head, ast.Constant) and isinstance(head.value, str) else ""


def _uses_shell(node: ast.Call, short: str) -> bool:
    if short in OS_SHELL or short in ALWAYS_SHELL:
        return True
    if short not in RUNNERS:
        return False
    shell = any(k.arg == "shell" and isinstance(k.value, ast.Constant) and k.value.value is True for k in node.keywords)
    return shell or Path(_first_argv(node)).name in SHELLS


def shell_calls(tree: ast.Module) -> list[tuple[int, str]]:
    bare = _os_names(tree)
    out = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = _call_name(node, bare)
        owner, _, short = name.rpartition(".")
        if name and owner in ("", "os", "subprocess") and _uses_shell(node, short):
            out.append((node.lineno, name))
    return sorted(out)


def call_hits(mods: list[Module], trees: dict[Path, ast.Module], exempt: frozenset[str]) -> list[Hit]:
    return [
        Hit(m.rel, line, "IM-09", f"calls a shell through {name}(): call the program directly")
        for m in mods
        if not m.is_test and m.path in trees and m.rel not in exempt
        for line, name in shell_calls(trees[m.path])
    ]


def other_python(root: Path) -> Iterator[tuple[str, str, Path]]:
    for rel, path in plugin_files(root):
        parts = Path(rel).parts
        if (
            path.suffix == ".py"
            and parts[2] not in ("src", "scripts")
            and "tests" not in parts
            and not is_test_file(path)
        ):
            yield parts[1], rel, path


def own_names(mods: list[Module], plugin: str) -> frozenset[str]:
    return frozenset(m.name.split(".")[0] for m in mods if m.plugin == plugin)


def other_python_hits(root: Path, mods: list[Module]) -> list[Hit]:
    out = []
    for plugin, rel, path in other_python(root):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=rel)
        except (SyntaxError, UnicodeDecodeError, OSError):
            out.append(Hit(rel, 0, "IM-06", "module does not parse"))
            continue
        out += [
            Hit(rel, line, "IM-09", f"calls a shell through {name}(): call the program directly")
            for line, name in shell_calls(tree)
        ]
        allowed = STDLIB | own_names(mods, plugin)
        for item in imports(tree):
            top = item.name.split(".")[0]
            if top not in allowed:
                detail = f"imports '{top}', which is not in the standard library or this plugin"
                out.append(Hit(rel, item.line, "IM-10", detail))
    return out


def _tool_text(path: Path) -> str:
    from devkit_lints.skill_lint import frontmatter

    try:
        data = frontmatter(path)
    except (ValueError, OSError):
        return ""
    return " ".join(str(data.get(key, "")) for key in TOOL_KEYS)


def tool_files(root: Path) -> list[tuple[str, Path]]:
    return [
        (rel, path)
        for rel, path in plugin_files(root)
        if path.name == "SKILL.md" or (path.suffix == ".md" and path.parent.name == "agents")
    ]


def form_hits(root: Path, exempt: frozenset[str]) -> list[Hit]:
    return [
        Hit(
            rel,
            1,
            "IM-11",
            f"the tool form Bash({form}) does not start with python3, uv run python, make or a git read",
        )
        for rel, path in tool_files(root)
        for form in BASH_FORM.findall(_tool_text(path))
        if form not in exempt and not any(form.startswith(start) or form == start.strip() for start in BASH_FORMS)
    ]
