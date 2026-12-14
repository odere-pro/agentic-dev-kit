from __future__ import annotations

import argparse
import json
import posixpath
from pathlib import Path
from typing import Any

from devkit_context.find import DEFAULT_LIMIT, Query, cut, find
from devkit_context.finding import FAIL, WARN, Finding
from devkit_context.git import Git, TimeLog
from devkit_context.index import build
from devkit_context.pack import Pack, pack
from devkit_context.validate import validate
from devkit_lints import lint_context, lint_frontmatter, lint_structure
from devkit_lints.lint_frontmatter import Scope
from devkit_lints.settings import CONTEXT_DEFAULTS, context_table

SCHEMA = 1
NAMES = frozenset({"find", "for", "validate", "check"})


class PathError(Exception):
    pass


def add_parsers(sub: Any, common: argparse.ArgumentParser) -> None:
    one = sub.add_parser("find", parents=[common], help="the documents that match a kind, a tag, a path or a text")
    one.add_argument("--kind", action="append", default=[], help="a kind; give it again for more kinds")
    one.add_argument("--tag", action="append", default=[], help="a tag that each row must have")
    one.add_argument("--path", default=None, help="a glob of paths, such as docs/adr/*")
    one.add_argument("--text", default="", help="terms that the description, title or headings hold")
    one.add_argument("--body", action="store_true", help="also match the body; print only the count of matches")
    one.add_argument("--records", action="store_true", help="also give the kinds record and generated")
    one.add_argument("--limit", type=int, default=DEFAULT_LIMIT, help="the most rows to print")
    two = sub.add_parser("for", parents=[common], help="the context pack: the files to read for a change")
    two.add_argument("paths", nargs="+", help="the paths of the change, from the root")
    two.add_argument("--req", default=None, help="a requirement ID; add each document that states it")
    two.add_argument("--records", action="store_true", help="add the records, each with a note")
    two.add_argument("--budget", type=int, default=None, help="the most lines; default: [context] max_pack_lines")
    three = sub.add_parser("validate", parents=[common], help="the findings CV-01 to CV-06 of each document")
    three.add_argument("paths", nargs="+", help="the Markdown files, from the root")
    three.add_argument("--strict", action="store_true", help="exit 1 on a WARN finding")
    sub.add_parser("check", parents=[common], help="the lints of front matter, structure and context layers")


def root_path(root: Path, raw: str, must_exist: bool) -> str:
    path = Path(raw)
    if path.is_absolute():
        try:
            raw = path.resolve().relative_to(root).as_posix()
        except ValueError:
            raise PathError(f"{raw} is not in the root") from None
    rel = posixpath.normpath(raw)
    if rel == ".." or rel.startswith("../"):
        raise PathError(f"{raw} is not in the root")
    if must_exist and not (root / rel).is_file():
        raise PathError(f"{rel} is not a file")
    return rel


def dump(command: str, **payload: Any) -> None:
    print(json.dumps({"schema": SCHEMA, "command": command, **payload}, sort_keys=True))


def run_find(args: argparse.Namespace, root: Path) -> int:
    if args.limit < 0:
        raise PathError("--limit must be 0 or more")
    query = Query(tuple(args.kind), tuple(args.tag), args.path, args.text, args.body, args.records)
    hits, rest = cut(find(build(root), query), args.limit)
    if args.json:
        dump("find", rows=[h.as_dict() for h in hits], cut=rest)
        return 0
    for hit in hits:
        e = hit.entry
        extra = "" if hit.body_matches is None else f" body={hit.body_matches}"
        print(f'{e.path} {e.kind or "-"} [{", ".join(e.tags)}] {e.lines} "{e.description}"{extra}')
    print(f"find: {len(hits)} rows" + (f", {rest} more rows cut by --limit" if rest else ""))
    return 0


def print_pack(result: Pack) -> None:
    for row in result.rows:
        note = f" ({row.note})" if row.note else ""
        print(f'{row.layer} {row.path} {row.kind or "-"} {row.lines} "{row.description}"{note}')
    for row, why in result.not_loaded:
        print(f"not_loaded {row.path} {row.lines} {why}")
    lines = sum(r.lines for r in result.rows)
    print(f"for: {len(result.rows)} rows, {lines} lines, {len(result.not_loaded)} not loaded")


def run_for(args: argparse.Namespace, root: Path) -> int:
    table = context_table(root, required=False) or CONTEXT_DEFAULTS
    budget = table["max_pack_lines"] if args.budget is None else args.budget
    if budget < 0:
        raise PathError("--budget must be 0 or more")
    paths = [root_path(root, raw, must_exist=False) for raw in args.paths]
    result = pack(root, paths, args.req, budget, args.records)
    if args.json:
        rest = [{**r.as_dict(), "reason": why} for r, why in result.not_loaded]
        dump("for", rows=[r.as_dict() for r in result.rows], not_loaded=rest)
    else:
        print_pack(result)
    return 0


def run_validate(args: argparse.Namespace, root: Path, scope: Scope, times: TimeLog | None) -> int:
    rels = [root_path(root, raw, must_exist=True) for raw in args.paths]
    front = scope if lint_frontmatter.load_scope(root) is not None else None
    limits = context_table(root, required=False) or CONTEXT_DEFAULTS
    git = times or Git(root)
    layout = lint_structure.load(root)
    code = layout.code if layout.file_table else None
    found = [f for rel in rels for f in validate(root, rel, git, front, limits, code)]
    fails, warns = (sum(1 for f in found if f.status == status) for status in (FAIL, WARN))
    if args.json:
        dump("validate", findings=[f.as_dict() for f in found], files=len(rels))
    else:
        for finding in found:
            print(f"{finding.path}: {finding.code} {finding.status} {finding.message}")
        print(f"validate: {len(rels)} files, {fails} FAIL, {warns} WARN")
    return 1 if fails or (warns and args.strict) else 0


def check_findings(root: Path) -> list[Finding]:
    scope = lint_frontmatter.load_scope(root)
    out = lint_frontmatter.lint(scope) if scope else []
    out += [Finding(p.where, p.code, FAIL, p.text) for p in lint_structure.lint(root, lint_structure.load(root))]
    out += [Finding(p.where, p.code, FAIL, p.text) for p in lint_context.lint(root)]
    return out


def run_check(args: argparse.Namespace, root: Path) -> int:
    try:
        found = check_findings(root)
    except (OSError, UnicodeDecodeError) as exc:
        raise PathError(f"a file cannot be read ({type(exc).__name__})") from None
    if args.json:
        dump("check", findings=[f.as_dict() for f in found])
    else:
        for finding in found:
            print(finding)
        print(f"check: {len(found)} problems")
    return 1 if found else 0


def run(args: argparse.Namespace, root: Path, scope: Scope, times: TimeLog | None = None) -> int:
    if not root.is_dir():
        raise PathError(f"the root {root} cannot be read: it is not a folder")
    if args.command == "find":
        return run_find(args, root)
    if args.command == "for":
        return run_for(args, root)
    if args.command == "validate":
        return run_validate(args, root, scope, times)
    return run_check(args, root)
