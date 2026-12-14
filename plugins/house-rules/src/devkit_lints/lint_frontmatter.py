from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from devkit_context.block import BlockRules, block_problems, description_of, read_fields, split_block
from devkit_context.finding import FAIL, Finding
from devkit_context.git import Git, GitLog
from devkit_lints import lint_structure, resolve_root
from devkit_lints.lint_style import check_text, md_files, ste_settings
from devkit_lints.settings import ConfigError, frontmatter_table

DESCRIPTION = (
    "Each Markdown file starts with a front matter block of description, tags and timestamp. "
    "devkit.toml [frontmatter] turns the lint on and sets the kinds, the scopes and the exempt files."
)


STARS = {"**/": "(?:.*/)?", "/**": "(?:/.*)?", "**": ".*"}


class RefError(Exception):
    pass


@dataclass(frozen=True)
class Scope:
    root: Path
    rules: BlockRules
    exempt: tuple[re.Pattern[str], ...]
    folders: dict[str, str]


def glob_regex(pattern: str) -> re.Pattern[str]:
    out, index = "", 0
    while index < len(pattern):
        step = next((s for s in STARS if pattern.startswith(s, index)), "")
        if step:
            out, index = out + STARS[step], index + len(step)
            continue
        char = pattern[index]
        out += {"*": "[^/]*", "?": "[^/]"}.get(char, re.escape(char))
        index += 1
    return re.compile(out + r"\Z")


def style_check(root: Path) -> Any:
    from devkit_lints import ste_rules

    level, vocab = ste_settings(root)
    glossary, keep = ste_rules.project_terms(root)

    def check(text: str) -> list[str]:
        return sorted({p.rule for p in check_text(text, "description", level, vocab, glossary, keep)})

    return check


def feature_folders(root: Path) -> dict[str, str]:
    layout = lint_structure.load(root)
    return {lint_structure.rel(root, f): f.name for f in lint_structure.feature_folders(root, layout)}


def load_scope(root: Path, required: bool = True) -> Scope | None:
    table = frontmatter_table(root, required)
    if table is None:
        return None
    try:
        style = style_check(root)
    except ValueError as exc:
        raise ConfigError(str(exc)) from None
    folders = feature_folders(root)
    rules = BlockRules(
        kinds=frozenset(table["kinds"]),
        scopes=frozenset(table["scopes"]),
        features=frozenset(folders.values()),
        max_description=table["max_description"],
        max_tags=table["max_tags"],
        style=style,
    )
    return Scope(root, rules, tuple(glob_regex(g) for g in table["exempt"]), folders)


def is_exempt(scope: Scope, rel: str) -> bool:
    return any(pattern.match(rel) for pattern in scope.exempt)


def target_files(scope: Scope) -> list[str]:
    rels = (path.relative_to(scope.root).as_posix() for path in md_files(scope.root))
    return [rel for rel in rels if not is_exempt(scope, rel)]


def feature_of(scope: Scope, rel: str) -> str | None:
    owners = [folder for folder in scope.folders if rel.startswith(folder + "/")]
    return scope.folders[max(owners, key=len)] if owners else None


def rules_for(scope: Scope, rel: str) -> BlockRules:
    return replace(scope.rules, path=rel, feature=feature_of(scope, rel))


def read(scope: Scope, rel: str) -> str:
    return (scope.root / rel).read_text(encoding="utf-8")


def file_problems(scope: Scope, rel: str) -> list[Finding]:
    split = split_block(read(scope, rel))
    if split is None:
        return [Finding(rel, "FB-01", FAIL, "no front matter block, or line 1 is not ---")]
    return block_problems(*split, rules_for(scope, rel))


def same_descriptions(scope: Scope, rels: list[str]) -> list[Finding]:
    owners: dict[str, list[str]] = defaultdict(list)
    for rel in rels:
        split = split_block(read(scope, rel))
        text = description_of(split[0]) if split else None
        if text:
            owners[text].append(rel)
    return [
        Finding(rel, "FB-03", FAIL, f"the description is the same as in {', '.join(o for o in group if o != rel)}")
        for group in owners.values()
        if len(group) > 1
        for rel in group
    ]


def timestamp_of(text: str | None) -> str | None:
    split = split_block(text) if text is not None else None
    return read_fields(split[0]).get("timestamp") if split else None


def changed_stamps(scope: Scope, rels: list[str], base: str, git: GitLog) -> list[Finding]:
    out = []
    for rel in rels:
        old = timestamp_of(git.show(base, rel))
        if old is not None and old != timestamp_of(read(scope, rel)):
            out.append(Finding(rel, "FB-07", FAIL, f"the timestamp changed after {base}"))
    return out


def lint(scope: Scope, base: str | None = None, git: GitLog | None = None) -> list[Finding]:
    rels = target_files(scope)
    out = [f for rel in rels for f in file_problems(scope, rel)] + same_descriptions(scope, rels)
    if base:
        log = git or Git(scope.root)
        if not log.has_ref(base):
            raise RefError(f"the git ref {base} does not resolve")
        out.extend(changed_stamps(scope, rels, base, log))
    return sorted(out, key=lambda f: (f.path, f.code, f.message))


def main(argv: list[str] | None = None, git: GitLog | None = None) -> int:
    ap = argparse.ArgumentParser(description=DESCRIPTION)
    ap.add_argument("--root", type=Path, default=None)
    ap.add_argument("--base", default=None, help="find each timestamp that changed after this git ref (FB-07)")
    args = ap.parse_args(argv)
    root = resolve_root(args.root)
    try:
        scope = load_scope(root)
    except ConfigError as exc:
        print(f"lint-frontmatter: {exc}", file=sys.stderr)
        return 2
    if scope is None:
        print("lint-frontmatter: off, devkit.toml has no [frontmatter] table")
        return 0
    try:
        problems = lint(scope, args.base, git)
    except RefError as exc:
        print(f"lint-frontmatter: {exc}", file=sys.stderr)
        return 2
    for problem in problems:
        print(problem)
    print(f"lint-frontmatter: {len(problems)} problems in {len(target_files(scope))} files")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
