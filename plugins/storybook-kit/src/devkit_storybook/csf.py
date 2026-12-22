from __future__ import annotations

import re

from devkit_storybook.jstext import QUOTED, Source, blocks, fields

GLOBALS = "Error|Map|Set|Date|Object|Symbol|Number|String|Boolean|Function|Promise"
DECLARED = r"^[ \t]*export[ \t]+(?:async[ \t]+)?(?:const|let|var|function|class)[ \t]+"
GLOBAL_EXPORT = re.compile(rf"{DECLARED}({GLOBALS})\b", re.MULTILINE)
GLOBAL_ALIAS = re.compile(rf"\bexport\s*\{{[^{{}}]*?\bas\s+({GLOBALS})\b")
LITERAL_EXPORT = re.compile(
    r"^[ \t]*export[ \t]+(?:const|let|var)[ \t]+(?!__namedExportsOrder\b)\w+[ \t]*"
    r"(?::[^=\n]{1,200})?=\s*(?:[\"'`\[]|-?\d)",
    re.MULTILINE,
)
STORY_FILTER = re.compile(r"\b(?:include|exclude)Stories\b")
DEFAULT_NAME = re.compile(r"\bexport\s+default\s+([A-Za-z_$][\w$]*)")
META_OBJECT = re.compile(r"\bexport\s+default\s*\{|\bdefineMeta\(\s*\{|\.meta\(\s*\{")
PLAY = re.compile(r"(?<![.\w])play\s*[:=(,}]|\b[A-Z]\w*\.(?:play\b|test\()")


def _meta_start(src: Source) -> int | None:
    named = DEFAULT_NAME.search(src.mask)
    if named:
        opener = re.compile(rf"\b(?:const|let|var)\s+{re.escape(named.group(1))}\b[^={{;]*=\s*\{{")
        found = opener.search(src.mask)
        if found:
            return found.end() - 1
    found = META_OBJECT.search(src.mask)
    return found.end() - 1 if found else None


def title_bars(src: Source) -> list[int]:
    start = _meta_start(src)
    span = fields(src, start).get("title") if start is not None else None
    found = QUOTED.search(src.code, *span) if span else None
    return [found.start()] if found and "|" in found.group(2) else []


def global_exports(src: Source) -> list[int]:
    if src.rel.endswith(".svelte"):
        return []
    return [found.start(1) for pattern in (GLOBAL_EXPORT, GLOBAL_ALIAS) for found in pattern.finditer(src.mask)]


def literal_exports(src: Source) -> list[int]:
    if src.rel.endswith(".svelte") or STORY_FILTER.search(src.mask):
        return []
    return [found.start() for found in LITERAL_EXPORT.finditer(src.mask)]


def has_play(src: Source) -> bool:
    return PLAY.search(src.mask) is not None


def switched_off(src: Source, level: str, opener: re.Pattern[str]) -> list[int]:
    value = re.compile(rf"""\btest["']?\s*:\s*["']{level}["']""")
    found = [value.search(src.code, *span) for span in blocks(src, opener)]
    return [hit.start() for hit in found if hit]
