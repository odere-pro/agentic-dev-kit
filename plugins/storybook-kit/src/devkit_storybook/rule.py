from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import TYPE_CHECKING

from devkit_storybook.jstext import Source

if TYPE_CHECKING:
    from devkit_storybook.project import Project

HIGH, MEDIUM, LOW = "HIGH", "MEDIUM", "LOW"
LEVELS = (HIGH, MEDIUM, LOW)
UPGRADE, QUALITY = "upgrade", "quality"


@dataclass(frozen=True)
class Hit:
    path: str
    line: int
    detail: str = ""


@dataclass(frozen=True)
class Finding:
    level: str
    rule: str
    path: str
    line: int
    message: str

    @property
    def order(self) -> tuple[int, str, str, int, str]:
        return LEVELS.index(self.level), self.rule, self.path, self.line, self.message

    def text(self) -> str:
        return f"{self.level} {self.rule} {self.path}:{self.line} {self.message}"


@dataclass(frozen=True)
class Rule:
    id: str
    level: str
    kind: str
    files: tuple[str, ...]
    message: str
    pattern: re.Pattern[str] | None = None
    check: Callable[[Source], Iterable[int]] | None = None
    scan: Callable[[Project], Iterable[Hit]] | None = None
    in_strings: bool = True

    def offsets(self, src: Source) -> Iterable[int]:
        if self.check:
            return self.check(src)
        text = src.code if self.in_strings else src.mask
        return [found.start() for found in self.pattern.finditer(text)] if self.pattern else []

    def hits(self, project: Project) -> list[Hit]:
        if self.scan:
            return list(self.scan(project))
        sources = {src.rel: src for name in self.files for src in project.files(name)}
        return [Hit(src.rel, src.line(at)) for src in sources.values() for at in self.offsets(src)]


def run(rules: Iterable[Rule], project: Project) -> set[Finding]:
    return {
        Finding(rule.level, rule.id, hit.path, hit.line, f"{hit.detail}{rule.message}")
        for rule in rules
        for hit in rule.hits(project)
    }
