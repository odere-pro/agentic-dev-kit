from __future__ import annotations

import posixpath
import re
from dataclasses import dataclass
from pathlib import Path

from devkit_context.index import Entry, build
from devkit_lints import lint_structure

MAP_HEAD = ("Feature", "What it does", "Imports")
OPEN_ITEMS = re.compile(r"^(\d+) open items?\b")
RECORD_NOTE = "record, not a rule"
FOLDER_DOCS = frozenset({"AGENTS.md", "TODO.md"})
REQ_RANK, LINK_RANK, TAG_RANK = 0, 1, 2


@dataclass(frozen=True)
class Row:
    layer: str
    path: str
    kind: str | None
    lines: int
    description: str
    note: str = ""

    def as_dict(self) -> dict[str, object]:
        out = {"layer": self.layer, "path": self.path, "kind": self.kind, "lines": self.lines}
        return {**out, "description": self.description, "note": self.note}


@dataclass(frozen=True)
class Pack:
    rows: tuple[Row, ...]
    not_loaded: tuple[tuple[Row, str], ...]


@dataclass(frozen=True)
class Tree:
    entries: dict[str, Entry]
    feature_roots: tuple[str, ...]


def _cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _names(cell: str) -> set[str]:
    words = {part.strip().strip("`").strip() for part in cell.split(",")}
    return {w for w in words if w and w.lower() != "none"}


def feature_map(text: str) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    inside = False
    for line in text.splitlines():
        if not line.strip().startswith("|"):
            inside = False
            continue
        cells = _cells(line)
        if tuple(cells) == MAP_HEAD:
            inside = True
        elif inside and len(cells) == len(MAP_HEAD) and not set(cells[0]) <= set("-: "):
            out[cells[0].strip("`")] = _names(cells[2])
    return out


def _parents(rel: str) -> list[str]:
    folder, out = posixpath.dirname(rel), []
    while folder:
        out.append(folder)
        folder = posixpath.dirname(folder)
    return out


def _row(layer: str, entry: Entry, note: str = "") -> Row:
    return Row(layer, entry.path, entry.kind, entry.lines, entry.description, note)


def _open_items(entry: Entry) -> int:
    match = OPEN_ITEMS.match(entry.bottom_line)
    return int(match.group(1)) if match else 0


def feature_of(tree: Tree, rel: str) -> tuple[str, str] | None:
    for top in tree.feature_roots:
        if rel.startswith(top + "/"):
            name = rel[len(top) + 1 :].split("/", 1)[0]
            if name and "/" in rel[len(top) + 1 :]:
                return top, name
    return None


def _folders(paths: list[str]) -> list[str]:
    chains = [_parents(p) for p in paths]
    depth = max((len(c) for c in chains), default=0)
    return list(dict.fromkeys(c[i] for i in range(depth) for c in chains if i < len(c)))


def folder_rows(tree: Tree, paths: list[str]) -> list[Row]:
    folders = _folders(paths)
    docs = [tree.entries[f"{f}/AGENTS.md"] for f in folders if f"{f}/AGENTS.md" in tree.entries]
    todos = [tree.entries[f"{f}/TODO.md"] for f in folders if f"{f}/TODO.md" in tree.entries]
    return [_row("L2", e) for e in docs] + [_row("L2", e) for e in todos if _open_items(e) > 0]


def neighbour_rows(tree: Tree, paths: list[str]) -> list[Row]:
    out: list[Row] = []
    for top, name in dict.fromkeys(f for p in paths if (f := feature_of(tree, p))):
        root_doc = tree.entries.get(f"{top}/AGENTS.md")
        imports = feature_map(root_doc.body).get(name, set()) if root_doc else set()
        out.extend(
            _row("L2", tree.entries[d]) for n in sorted(imports) if (d := f"{top}/{n}/AGENTS.md") in tree.entries
        )
    return out


def _states(entry: Entry, req: str) -> bool:
    return re.search(rf"(?<![\w-]){re.escape(req)}(?![\w-])", entry.description + "\n" + entry.body) is not None


def _rank(entry: Entry, req: str | None, linked: set[str], features: set[str]) -> int | None:
    if req and _states(entry, req):
        return REQ_RANK
    if entry.path in linked:
        return LINK_RANK
    return TAG_RANK if features & set(entry.tags[1:]) else None


def design_rows(tree: Tree, paths: list[str], l2: list[Row], req: str | None, records: bool) -> list[Row]:
    features = {f[1] for p in paths if (f := feature_of(tree, p))}
    linked = {link for r in l2 if r.layer == "L2" for link in tree.entries[r.path].links}
    ranked = []
    for entry in tree.entries.values():
        skip = (entry.is_record and not records) or posixpath.basename(entry.path) in FOLDER_DOCS
        rank = None if skip else _rank(entry, req, linked, features)
        if rank is not None:
            ranked.append((rank, entry.path, _row("L3", entry, RECORD_NOTE if entry.is_record else "")))
    return [row for _, _, row in sorted(ranked, key=lambda t: (t[0], t[1]))]


def _unique(rows: list[Row]) -> list[Row]:
    seen: set[str] = set()
    out = []
    for row in rows:
        if row.path not in seen:
            seen.add(row.path)
            out.append(row)
    return out


def plan(tree: Tree, paths: list[str], req: str | None, budget: int, records: bool) -> Pack:
    top = [_row("L0", tree.entries["AGENTS.md"])] if "AGENTS.md" in tree.entries else []
    l2 = _unique(top + folder_rows(tree, paths) + neighbour_rows(tree, paths))
    rows = _unique(l2 + design_rows(tree, paths, l2, req, records))
    kept, rest = rows[: len(l2)], list[tuple[Row, str]]()
    total = sum(r.lines for r in kept)
    for row in rows[len(l2) :]:
        if total + row.lines > budget:
            rest.append((row, "budget"))
            continue
        kept.append(row)
        total += row.lines
    return Pack(tuple(kept), tuple(rest))


def tree_of(root: Path) -> Tree:
    layout = lint_structure.load(root)
    tops = tuple(lint_structure.rel(root, f) for f in lint_structure.root_folders(root, layout))
    return Tree({e.path: e for e in build(root)}, tops)


def pack(root: Path, paths: list[str], req: str | None, budget: int, records: bool) -> Pack:
    marked = [f"{p.rstrip('/')}/" if p != "." and (root / p).is_dir() else p for p in paths]
    return plan(tree_of(root), marked, req, budget, records)
