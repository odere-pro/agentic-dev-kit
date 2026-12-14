from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from devkit_context import commands, scaffold
from devkit_context.block import read_fields, real_time, split_block, tag_list
from devkit_context.finding import FAIL, Finding
from devkit_context.git import Git, GitLog, TimeLog
from devkit_context.write import restore, stamp
from devkit_lints import resolve_root
from devkit_lints.lint_frontmatter import Scope, is_exempt, load_scope, read, rules_for, target_files
from devkit_lints.settings import ConfigError

SCHEMA = 1
Clock = Callable[[], datetime]


class InputError(Exception):
    pass


def parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--root", type=Path, default=argparse.SUPPRESS)
    common.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help="print one JSON object")
    ap = argparse.ArgumentParser(prog="devkit-context", description="Front matter tools: stamp, restore and tags.")
    ap.add_argument("--root", type=Path, default=None)
    ap.add_argument("--json", action="store_true", help="print one JSON object with a schema number")
    sub = ap.add_subparsers(dest="command", required=True)
    one = sub.add_parser("stamp", parents=[common], help="add a front matter block to a file that has none")
    one.add_argument("path", type=Path)
    one.add_argument("--description", required=True)
    one.add_argument("--tags", required=True, help="comma-separated tags, the kind first")
    one.add_argument("--timestamp", default=None, help="YYYY-MM-DDTHH:MM:SSZ; default: the first commit time")
    back = sub.add_parser(
        "restore", parents=[common], help="put the committed block back on a file that a generator wrote again"
    )
    back.add_argument("path", type=Path)
    sub.add_parser("tags", parents=[common], help="each kind, scope and feature tag with the count of files")

    commands.add_parsers(sub, common)
    scaffold.add_parser(sub, common)
    return ap


def relative(root: Path, path: Path) -> str:
    full = path if path.is_absolute() else Path.cwd() / path
    try:
        rel = full.resolve().relative_to(root).as_posix()
    except ValueError:
        raise InputError(f"{path} is not in the root {root.name}") from None
    if not full.is_file():
        raise InputError(f"{rel} is not a file")
    return rel


def run_stamp(args: argparse.Namespace, scope: Scope, git: GitLog, clock: Clock) -> tuple[str, list[Finding]]:
    rel = relative(scope.root, args.path)
    if args.timestamp is not None and not real_time(args.timestamp):
        raise InputError("--timestamp must be a real UTC time in the form YYYY-MM-DDTHH:MM:SSZ")
    if is_exempt(scope, rel):
        return rel, [Finding(rel, "WR-03", FAIL, "the file is exempt: its front matter belongs to a different tool")]
    tags = [tag.strip() for tag in args.tags.split(",")]
    return rel, stamp(
        scope.root / rel,
        args.description,
        tags,
        args.timestamp,
        lambda: git.first_time(rel) or clock(),
        rules_for(scope, rel),
    )


def run_restore(args: argparse.Namespace, scope: Scope, git: GitLog) -> tuple[str, list[Finding]]:
    rel = relative(scope.root, args.path)
    return rel, restore(scope.root / rel, scope.root, git)


def tag_rows(scope: Scope) -> list[dict[str, object]]:
    found: list[list[str]] = []
    for rel in target_files(scope):
        split = split_block(read(scope, rel))
        tags = tag_list(read_fields(split[0]).get("tags", "")) if split else None
        found.append(tags or [])
    groups = [
        ("kind", sorted(scope.rules.kinds)),
        ("scope", sorted(scope.rules.scopes)),
        ("feature", sorted(scope.rules.features)),
    ]
    rows: list[dict[str, object]] = []
    for group, names in groups:
        for name in names:
            count = sum(1 for tags in found if name in (tags[:1] if group == "kind" else tags[1:]))
            rows.append({"group": group, "tag": name, "files": count})
    return rows


def emit(args: argparse.Namespace, rel: str, findings: list[Finding], changed: bool) -> int:
    failed = any(f.status == FAIL for f in findings)
    if args.json:
        payload = {"schema": SCHEMA, "command": args.command, "path": rel, "changed": changed}
        print(json.dumps({**payload, "findings": [f.as_dict() for f in findings]}, sort_keys=True))
    else:
        for finding in findings:
            print(finding)
        print(f"{args.command}: {rel} {'written' if changed else 'unchanged'}")
    return 1 if failed else 0


def text_of(path: Path) -> str | None:
    return path.read_text(encoding="utf-8") if path.is_file() else None


def run_write(args: argparse.Namespace, scope: Scope, git: GitLog, clock: Clock) -> int:
    target = scope.root / relative(scope.root, args.path)
    before = text_of(target)
    rel, findings = run_stamp(args, scope, git, clock) if args.command == "stamp" else run_restore(args, scope, git)
    return emit(args, rel, findings, text_of(target) != before)


def emit_tags(args: argparse.Namespace, rows: list[dict[str, object]]) -> int:
    if args.json:
        print(json.dumps({"schema": SCHEMA, "command": "tags", "tags": rows}, sort_keys=True))
    else:
        for row in rows:
            print(f"{row['group']} {row['tag']} {row['files']}")
    return 0


def dispatch(args: argparse.Namespace, scope: Scope, git: GitLog, clock: Clock, times: TimeLog | None = None) -> int:
    if args.command in commands.NAMES:
        return commands.run(args, scope.root, scope, times)
    if args.command == "tags":
        return emit_tags(args, tag_rows(scope))
    if args.command == "new-feature":
        return scaffold.run(args, scope.root, clock)
    return run_write(args, scope, git, clock)


def main(
    argv: list[str] | None = None,
    *,
    git: GitLog | None = None,
    clock: Clock | None = None,
    times: TimeLog | None = None,
) -> int:
    args = parser().parse_args(argv)
    root = resolve_root(args.root)
    try:
        scope = load_scope(root, required=False)
        if scope is None:
            raise ConfigError("devkit.toml [frontmatter] could not be read")
        return dispatch(args, scope, git or Git(root), clock or (lambda: datetime.now(UTC)), times)
    except (ConfigError, InputError, commands.PathError) as exc:
        print(f"devkit-context: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
