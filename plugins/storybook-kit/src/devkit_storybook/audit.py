from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

from devkit_storybook.books import find
from devkit_storybook.files import BadInput, folder, plural, rel, tree
from devkit_storybook.guide import guide
from devkit_storybook.project import Project
from devkit_storybook.rule import HIGH, LOW, MEDIUM, QUALITY, UPGRADE, Finding, run
from devkit_storybook.rules_quality import RULES as QUALITY_RULES
from devkit_storybook.rules_upgrade import RULES as UPGRADE_RULES

RULES = (*UPGRADE_RULES, *QUALITY_RULES)


def projects(root: Path) -> list[Project]:
    files = tree(root)
    books = find(root, files)
    folders = tuple(book.folder for book in books)
    return [Project(book, tuple(files), folders) for book in books]


def audit(found: list[Project], only: str | None) -> list[Finding]:
    rules = [rule for rule in RULES if only in (None, rule.kind)]
    findings = {finding for project in found for finding in run(rules, project)}
    return sorted(findings, key=lambda f: f.order)


def _guide(found: list[Project]) -> tuple[list[str], int]:
    lines, still_open = [], 0
    for project in found:
        place = rel(project.book.root, project.book.folder) if len(found) > 1 else ""
        rows, count = guide(project, place)
        lines += rows
        still_open += count
    return lines, still_open


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check each Storybook under a folder: upgrade rules, quality, guide.")
    parser.add_argument("path", type=Path, nargs="?", default=Path.cwd(), help="same as --root")
    parser.add_argument("--root", type=Path)
    parser.add_argument("--only", choices=(UPGRADE, QUALITY), default=None)
    args = parser.parse_args(argv)
    try:
        found = projects(folder(args.root or args.path))
    except BadInput as exc:
        print(f"audit: {exc}", file=sys.stderr)
        return 2
    if not found:
        print("audit: 0 storybooks")
        return 1
    findings = audit(found, args.only)
    for finding in findings:
        print(finding.text())
    lines, still_open = _guide(found) if args.only != UPGRADE else ([], 0)
    for line in lines:
        print(line)
    levels = Counter(finding.level for finding in findings)
    last = "guide not checked" if args.only == UPGRADE else f"{plural(still_open, 'guide item')} open"
    print(f"audit: {levels[HIGH]} high, {levels[MEDIUM]} medium, {levels[LOW]} low, {last}")
    return 1 if levels[HIGH] or levels[MEDIUM] else 0


if __name__ == "__main__":
    sys.exit(main())
