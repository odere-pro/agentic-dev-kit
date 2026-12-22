from __future__ import annotations

import re
from pathlib import Path

from devkit_storybook.books import Storybook
from devkit_storybook.files import read, rel
from devkit_storybook.record import load_toml

DOCS = ("AGENTS.md", "CLAUDE.md")
SKILL_HOMES = (".claude/skills", ".agents/skills")
OFFICIAL = frozenset(
    {
        "component-docs",
        "storybook-setup",
        "storybook-upgrade",
        "storybook-init",
        "test-stories",
        "ui-review",
        "write-stories",
    }
)
FRONT = re.compile(r"\A---[ \t]*\n(.*?)\n---[ \t]*(?:\n|\Z)", re.DOTALL)
ABOUT = re.compile(r"\bstor(?:y|ies|ybook)\b", re.IGNORECASE)


def _named(root: Path) -> list[Path]:
    config = root / "devkit.toml"
    table = load_toml(config).get("storybook") if config.is_file() else None
    listed = table.get("rules") if isinstance(table, dict) else None
    return [root / str(item) for item in listed] if isinstance(listed, list) else []


def _skills(folder: Path) -> list[Path]:
    out = []
    for home in SKILL_HOMES:
        for path in sorted((folder / home).glob("*/SKILL.md")):
            front = FRONT.match(read(path).replace("\r\n", "\n"))
            if path.parent.name not in OFFICIAL and front and ABOUT.search(front.group(1)):
                out.append(path)
    return out


def project_rules(book: Storybook) -> list[str]:
    root, folder = book.root, book.folder
    found = [root / name for name in DOCS] + [folder / name for name in DOCS]
    if book.config:
        found.append(book.config / "AGENTS.md")
    found += [*_named(root), *_skills(root), *_skills(folder)]
    seen: dict[Path, str] = {}
    for path in found:
        if path.is_file():
            seen.setdefault(path.resolve(), rel(root, path))
    return list(seen.values())
