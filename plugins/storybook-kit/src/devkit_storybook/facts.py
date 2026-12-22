from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from devkit_storybook.books import Storybook, addons, find, framework
from devkit_storybook.files import BadInput, folder, plural, rel
from devkit_storybook.packages import Version, mismatches, version
from devkit_storybook.project_rules import project_rules
from devkit_storybook.record import PLUGIN, SOURCES, compare

TOOLS = ("vite", "vitest", "typescript")
SKILLS_SINCE = 11
CORE = "@storybook/"
REFERENCES = (
    (re.compile(r"astro"), "references/astro.md"),
    (re.compile(r"svelte"), "references/svelte.md"),
    (re.compile(r"(?<!p)react|nextjs|tanstack"), "references/react.md"),
)
NOT_INSTALLED = "declared, not installed"
DECLARED = "declared"


def _version_line(found: Version | None) -> str:
    if found is None:
        return "unknown"
    return f"{found.text} ({'installed' if found.installed else NOT_INSTALLED})"


def _tool(book: Storybook, name: str) -> str | None:
    found = version(name, book.folder, book.root)
    if found is None:
        return None
    return f"{name} {found.text}" + ("" if found.installed else f" ({DECLARED})")


def _framework_line(book: Storybook) -> str:
    name = framework(book.main)
    if name is None:
        return "unknown"
    found = version(name, book.folder, book.root)
    owner = "core" if name.startswith(CORE) else "community"
    if found is None:
        return f"{name} ({owner}, {'local' if name.startswith('.') else 'not in package.json'})"
    return f"{name} {found.text} ({owner}{'' if found.installed else f', {DECLARED}'})"


def _skills_line(found: Version | None) -> str:
    if found is None or not found.numbers:
        return "none, the version of this Storybook is unknown"
    if found.numbers[0] < SKILLS_SINCE:
        return f"none, this Storybook is older than {SKILLS_SINCE}"
    return "npx storybook skills <id>"


def reference(name: str | None) -> str:
    return next((path for pattern, path in REFERENCES if name and pattern.search(name)), "none")


def report(book: Storybook, record: Path) -> tuple[list[str], bool]:
    core = version("storybook", book.folder, book.root)
    wrong = mismatches(book.folder, book.root)
    rows = {
        "version": _version_line(core),
        "config": rel(book.root, book.config) if book.config else "none",
        "framework": _framework_line(book),
        "addons": ", ".join(addons(book.main)) or "none",
        "tools": ", ".join(filter(None, (_tool(book, name) for name in TOOLS))) or "none",
        "mismatch": ", ".join(wrong) or "none",
        "built-in skills": _skills_line(core),
        "record": compare(record, core),
        "read": reference(framework(book.main)),
        "project rules": ", ".join(project_rules(book)) or "none",
    }
    head = f"storybook: {rel(book.root, book.folder)}"
    return [head, *(f"  {key}: {value}" for key, value in rows.items())], bool(wrong)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Print the facts of each Storybook under a folder. Reads files only.")
    parser.add_argument("path", type=Path, nargs="?", default=Path.cwd(), help="same as --root")
    parser.add_argument("--root", type=Path)
    parser.add_argument("--record", type=Path, default=PLUGIN / SOURCES)
    args = parser.parse_args(argv)
    try:
        books = find(folder(args.root or args.path))
        reports = [report(book, args.record) for book in books]
    except BadInput as exc:
        print(f"facts: {exc}", file=sys.stderr)
        return 2
    for lines, _ in reports:
        print("\n".join(lines))
    print(f"facts: {plural(len(books), 'storybook')}")
    return 1 if not books or any(wrong for _, wrong in reports) else 0


if __name__ == "__main__":
    sys.exit(main())
