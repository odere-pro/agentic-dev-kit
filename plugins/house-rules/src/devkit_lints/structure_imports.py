from __future__ import annotations

import ast
from collections.abc import Iterator
from pathlib import Path

Found = tuple[str, str, str]


def python_files(folder: Path, skip: frozenset[str] = frozenset()) -> list[Path]:
    return [
        p
        for p in sorted(folder.rglob("*.py"))
        if not any(
            part.startswith(".") or part in skip or part == "__pycache__" for part in p.relative_to(folder).parts
        )
    ]


def prefix_of(root_folder: Path) -> list[str]:
    parts: list[str] = []
    place = root_folder
    while (place / "__init__.py").is_file() and place.parent != place:
        parts.insert(0, place.name)
        place = place.parent
    return parts


def package_of(root_folder: Path, path: Path) -> list[str]:
    return [*prefix_of(root_folder), *path.relative_to(root_folder).parts[:-1]]


def local(prefix: list[str], dotted: str) -> str:
    parts = dotted.split(".")
    return ".".join(parts[len(prefix) :]) if prefix and parts[: len(prefix)] == prefix else dotted


def absolute(package: list[str], node: ast.ImportFrom) -> str | None:
    if node.level == 0:
        return node.module
    if node.level > len(package):
        return None
    base = package[: len(package) - node.level + 1]
    return ".".join([*base, *([node.module] if node.module else [])])


def targets(root_folder: Path, path: Path, tree: ast.Module) -> Iterator[tuple[int, str]]:
    prefix = prefix_of(root_folder)
    package = package_of(root_folder, path)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield node.lineno, local(prefix, alias.name)
        elif isinstance(node, ast.ImportFrom):
            module = absolute(package, node)
            if module is None:
                continue
            yield node.lineno, local(prefix, module)
            bound = bound_names(root_folder, local(prefix, module))
            for alias in node.names:
                if alias.name not in bound:
                    yield node.lineno, local(prefix, f"{module}.{alias.name}")


def bound_names(root_folder: Path, dotted: str) -> set[str]:
    init = root_folder.joinpath(*dotted.split(".")) / "__init__.py"
    try:
        tree = ast.parse(init.read_text(encoding="utf-8")) if init.is_file() else None
    except (SyntaxError, UnicodeDecodeError, ValueError):
        return set()
    out: set[str] = set()
    for node in tree.body if tree else []:
        if isinstance(node, ast.Import | ast.ImportFrom):
            out.update((a.asname or a.name).split(".")[0] for a in node.names)
        elif isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
            out.add(node.name)
        elif isinstance(node, ast.Assign | ast.AnnAssign):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            out.update(t.id for t in targets if isinstance(t, ast.Name))
    return out


def is_submodule(root_folder: Path, dotted: str) -> bool:
    parts = dotted.split(".")
    if len(parts) < 2:
        return False
    place = root_folder.joinpath(*parts)
    return place.with_suffix(".py").is_file() or (place / "__init__.py").is_file()


def file_imports(root_folder: Path, path: Path) -> list[tuple[int, str]] | None:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except (SyntaxError, UnicodeDecodeError, ValueError):
        return None
    return list(targets(root_folder, path, tree))


def file_problems(
    root_folder: Path, path: Path, owner: str, allowed: set[str], features: set[str], public: bool
) -> list[tuple[int, str, str]]:
    found = file_imports(root_folder, path)
    if found is None:
        return [(1, "FS-10", "the file does not parse, so its imports are not checked")]
    out: list[tuple[int, str, str]] = []
    seen: set[tuple[int, str, str]] = set()
    for line, dotted in found:
        feature = dotted.split(".")[0]
        if feature == owner or feature not in features:
            continue
        if feature not in allowed:
            item = (line, "FS-10", f"imports {feature}, which the feature map row of {owner} does not name")
        elif public and is_submodule(root_folder, dotted):
            item = (line, "FS-12", f"imports {dotted}, a submodule of {feature}; import the package {feature}")
        else:
            continue
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def import_problems(
    root_folder: Path,
    declared: dict[str, set[str]],
    features: list[str] | None = None,
    public: bool = False,
    skip: frozenset[str] = frozenset(),
    base: Path | None = None,
) -> list[Found]:
    names = set(features) if features is not None else {p.name for p in root_folder.iterdir() if p.is_dir()}
    base = base or root_folder.parent
    out: list[Found] = []
    for owner in sorted(names):
        allowed = declared.get(owner, set())
        for path in python_files(root_folder / owner, skip):
            where = path.relative_to(base).as_posix()
            for line, code, text in file_problems(root_folder, path, owner, allowed, names, public):
                out.append((f"{where}:{line}", code, text))
    return out


def reach(declared: dict[str, set[str]], start: str) -> set[str]:
    seen: set[str] = set()
    todo = [start]
    while todo:
        for nxt in sorted(declared.get(todo.pop(), set()) & set(declared)):
            if nxt not in seen:
                seen.add(nxt)
                todo.append(nxt)
    return seen


def cycles(declared: dict[str, set[str]]) -> list[list[str]]:
    reached = {node: reach(declared, node) for node in declared}
    groups = {
        tuple(sorted(other for other in declared if other in reached[node] and node in reached[other]))
        for node in declared
        if node in reached[node]
    }
    return sorted(list(group) for group in groups)
