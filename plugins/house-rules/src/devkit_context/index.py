from __future__ import annotations

import posixpath
import re
from dataclasses import dataclass, field
from pathlib import Path

from devkit_context.block import description_of, read_fields, split_block, tag_list
from devkit_lints.lint_links import CODE_SPAN, LINK, SCHEME, split_doc
from devkit_lints.lint_style import md_files
from devkit_lints.settings import ConfigError

HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
BOTTOM = re.compile(r"^\**Bottom line:\**\s*(.*)$")
RECORD_KINDS = frozenset({"record", "generated"})


@dataclass(frozen=True)
class Entry:
    path: str
    kind: str | None
    tags: tuple[str, ...]
    description: str
    timestamp: str
    title: str
    bottom_line: str
    headings: tuple[str, ...]
    lines: int
    links: tuple[str, ...]
    body: str = field(default="", repr=False, compare=False)

    @property
    def is_record(self) -> bool:
        return self.kind in RECORD_KINDS

    @property
    def folder(self) -> str:
        return posixpath.dirname(self.path)

    def as_dict(self) -> dict[str, object]:
        return {
            "path": self.path,
            "kind": self.kind,
            "tags": list(self.tags),
            "lines": self.lines,
            "description": self.description,
        }


def resolve_link(rel: str, target: str) -> str | None:
    file_part = target.split("#", 1)[0].split("?", 1)[0]
    if not file_part or SCHEME.match(target):
        return None
    joined = file_part.lstrip("/") if file_part.startswith("/") else posixpath.join(posixpath.dirname(rel), file_part)
    norm = posixpath.normpath(joined)
    return None if norm == ".." or norm.startswith("../") else norm


def _prose(body: str) -> list[str]:
    return [raw for _, raw in split_doc(body.splitlines()).prose]


def _links(rel: str, prose: list[str]) -> tuple[str, ...]:
    found = (resolve_link(rel, t) for raw in prose for t in LINK.findall(CODE_SPAN.sub("", raw)))
    return tuple(dict.fromkeys(link for link in found if link))


def _bottom(prose: list[str]) -> str:
    return next((m.group(1).strip() for raw in prose if (m := BOTTOM.match(raw.strip()))), "")


def entry_of(rel: str, text: str) -> Entry:
    split = split_block(text)
    head, body = split if split else ([], text)
    fields = read_fields(head)
    tags = tuple(tag_list(fields.get("tags", "")) or ())
    prose = _prose(body)
    headings = tuple(m.group(2) for raw in prose if (m := HEADING.match(raw)))
    return Entry(
        path=rel,
        kind=tags[0] if tags else None,
        tags=tags,
        description=description_of(head) or "",
        timestamp=fields.get("timestamp", ""),
        title=headings[0] if headings else "",
        bottom_line=_bottom(prose),
        headings=headings,
        lines=len(text.splitlines()),
        links=_links(rel, prose),
        body=body,
    )


def build(root: Path) -> list[Entry]:
    out = []
    for path in md_files(root):
        rel = path.relative_to(root).as_posix()
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            raise ConfigError(f"{rel} cannot be read ({type(exc).__name__})") from None
        out.append(entry_of(rel, text))
    return sorted(out, key=lambda e: e.path)
