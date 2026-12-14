from __future__ import annotations

import argparse
import fnmatch
import json
import re
import sys
from collections.abc import Callable
from dataclasses import replace
from datetime import datetime
from pathlib import Path, PurePosixPath

from devkit_context.block import block_problems, render_block, split_block, utc_text
from devkit_lints import lint_frontmatter, lint_structure
from devkit_lints.settings import frontmatter_table
from devkit_lints.structure_tables import FILE_HEAD, MAP_HEAD, cells

SCHEMA = 1
NAME = re.compile(r"^[a-z][a-z0-9]*(_[a-z0-9]+)*$")
MAX_DESCRIPTION = 200
Clock = Callable[[], datetime]


class ScaffoldError(ValueError):
    pass


def check_name(root: Path, folder: str, layout: lint_structure.Layout) -> tuple[Path, str]:
    path = PurePosixPath(folder.rstrip("/"))
    if path.is_absolute() or ".." in path.parts or len(path.parts) < 2:
        raise ScaffoldError(f"{folder} must be a path in the repo: <root>/<feature>")
    if not NAME.match(path.name):
        raise ScaffoldError(f"{path.name} is not a lower-case snake case name")
    parent = path.parent.parts
    if not any(_same(parent, PurePosixPath(p).parts) for p in layout.roots):
        raise ScaffoldError(f"{path.parent} is not in [structure] roots: {', '.join(layout.roots)}")
    if (root / path).exists():
        raise ScaffoldError(f"{path} exists")
    if not (root / path.parent / "AGENTS.md").is_file():
        raise ScaffoldError(f"{path.parent}/AGENTS.md is missing; the feature map row goes there")
    return root / path, path.name


def _same(parts: tuple[str, ...], pattern: tuple[str, ...]) -> bool:
    return len(parts) == len(pattern) and all(fnmatch.fnmatchcase(a, b) for a, b in zip(parts, pattern, strict=True))


def check_description(root: Path, description: str) -> None:
    table = frontmatter_table(root)
    limit = table["max_description"] if table else MAX_DESCRIPTION
    bad = [char for char in ('"', "\\", "|", "\n") if char in description]
    if bad or not description.endswith(".") or not 1 < len(description) <= limit:
        raise ScaffoldError(
            f'the description must be one line of 2 to {limit} characters that ends with a period, with no ", \\ or |'
        )


def block_check(root: Path, name: str, docs: dict[Path, str]) -> None:
    scope = lint_frontmatter.load_scope(root, required=False)
    if scope is None:
        return
    for path, text in docs.items():
        rel = path.relative_to(root).as_posix()
        rules = replace(lint_frontmatter.rules_for(scope, rel), features=scope.rules.features | {name}, feature=name)
        split = split_block(text)
        found = block_problems(*split, rules) if split else []
        if found:
            raise ScaffoldError(f"the block of {rel} would fail: " + "; ".join(f"{f.code} {f.message}" for f in found))


def agents_text(name: str, description: str, stamp: str, marker: str, test: str) -> str:
    head = " | ".join(FILE_HEAD)
    return (
        render_block(description, ["agents", name], stamp)
        + f"\n# {name}\n\n**Bottom line:** {description}\n\n"
        + f"## Why\n\nThe feature {name} owns one part of the work. Write here why it is a feature of its own.\n\n"
        + f"## How\n\n| {head} |\n|---|---|\n| `{marker}` | The public names of the feature |\n\n"
        + f"- **Tests:** `{test}` holds the first test. It fails until the first behaviour exists.\n"
    )


def todo_text(name: str, stamp: str) -> str:
    return (
        render_block(f"The open items of the feature {name}.", ["todo", name], stamp)
        + f"\n# TODO: {name}\n\n**Bottom line:** 0 open items. Remove an item when it is done.\n"
    )


def test_text(name: str, req: str) -> str:
    return (
        "import pytest\n\n\n"
        f'@pytest.mark.req("{req}")\n'
        f"def test_{name}_has_its_first_behaviour() -> None:\n"
        f'    pytest.fail("write the first test of {name}")\n'
    )


def with_row(text: str, name: str, description: str) -> str:
    row = f"| `{name}` | {description} | none |"
    lines = text.rstrip("\n").split("\n")
    for index, line in enumerate(lines):
        if line.strip().startswith("|") and tuple(cells(line)[:3]) == MAP_HEAD:
            end = index + 1
            while end < len(lines) and lines[end].strip().startswith("|"):
                end += 1
            return "\n".join([*lines[:end], row, *lines[end:]]) + "\n"
    head = " | ".join(MAP_HEAD)
    return "\n".join([*lines, "", "## Feature map", "", f"| {head} |", "|---|---|---|", row]) + "\n"


def new_feature(
    root: Path, folder: str, description: str, now: Clock, req: str | None = None, write: bool = True
) -> list[Path]:
    layout = lint_structure.load(root)
    target, name = check_name(root, folder, layout)
    check_description(root, description)
    stamp = utc_text(now())
    marker = layout.marker or "__init__.py"
    test = f"tests/test_{name}.py" if layout.tests == "folder" else f"test_{name}.py"
    root_doc = target.parent / "AGENTS.md"
    files = {
        target / "AGENTS.md": agents_text(name, description, stamp, marker, test),
        target / "TODO.md": todo_text(name, stamp),
        target / marker: "",
        target / test: test_text(name, req or f"{name.upper().replace('_', '-')}-01"),
        root_doc: with_row(root_doc.read_text(encoding="utf-8"), name, description),
    }
    block_check(root, name, {p: files[p] for p in (target / "AGENTS.md", target / "TODO.md")})
    if write:
        for path, text in files.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
    return sorted(files)


def add_parser(sub: argparse._SubParsersAction[argparse.ArgumentParser], common: argparse.ArgumentParser) -> None:
    one = sub.add_parser("new-feature", parents=[common], help="make a feature folder that passes the folder checks")
    one.add_argument("folder", help="the path of the new folder: <root>/<name>")
    one.add_argument("--description", required=True, help="one sentence that ends with a period")
    one.add_argument("--req", default=None, help="the requirement id of the first test")
    one.add_argument("--dry-run", action="store_true", help="print the paths and write no file")


def run(args: argparse.Namespace, root: Path, clock: Clock) -> int:
    try:
        paths = new_feature(root, args.folder, args.description, clock, args.req, write=not args.dry_run)
    except ScaffoldError as exc:
        print(f"devkit-context: new-feature: {exc}", file=sys.stderr)
        return 2
    rels = [p.relative_to(root).as_posix() for p in paths]
    if args.json:
        payload = {"schema": SCHEMA, "command": "new-feature", "paths": rels, "written": not args.dry_run}
        print(json.dumps(payload, sort_keys=True))
    else:
        print("\n".join(rels))
    return 0
