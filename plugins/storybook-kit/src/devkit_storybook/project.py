from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

from devkit_storybook.books import Storybook, addons, story_roots
from devkit_storybook.files import inside, load, normal, rel, upward
from devkit_storybook.jstext import Source, blank, blocks, quoted
from devkit_storybook.packages import declared_names

STORY = re.compile(r"\.(?:stories|story)\.(?:[cm]?[jt]sx?|svelte|vue)$")
CODE = re.compile(r"(?<!\.d)\.(?:[cm]?[jt]sx?|svelte|vue|astro)$")
MINIFIED = re.compile(r"\.min\.[cm]?js$")
TEST = re.compile(r"\.(?:test|spec)\.[cm]?[jt]sx?$")
PREVIEW = re.compile(r"preview\.[cm]?[jt]sx?")
SETUP_NAME = re.compile(r"vitest[.\-_]?setup|setup[.\-_]?vitest", re.IGNORECASE)
RUNNER_CONFIG = re.compile(r"(?:vite|vitest)(?:\.[\w-]+)*\.config\.[cm]?[jt]s|vitest\.workspace\.[cm]?[jt]s")
SETUP_FILES = re.compile(r"\bsetupFiles\s*:\s*\[")
SETUP_FILE = re.compile(r"""\bsetupFiles\s*:\s*["']([^"'\n]+)["']""")
VITEST_ADDON = re.compile(r"@storybook/(?:experimental-)?addon-(?:vitest|test)$")
SCRIPTS = re.compile(r'"scripts"\s*:\s*\{')


def only_scripts(src: Source) -> Source:
    start, end = next(blocks(src, SCRIPTS), (0, 0))
    code = blank(src.code[:start]) + src.code[start:end] + blank(src.code[end:])
    return Source(src.rel, src.text, code, code)


@dataclass(frozen=True)
class Project:
    book: Storybook
    tree: tuple[Path, ...]
    others: tuple[Path, ...] = ()

    @cached_property
    def roots(self) -> list[Path]:
        return story_roots(self.book)

    @cached_property
    def paths(self) -> list[Path]:
        nested = [p for p in self.others if p != self.book.folder and inside(self.book.folder, p)]
        own = [p for p in self.tree if inside(self.book.folder, p) and not any(inside(n, p) for n in nested)]
        reached = [p for p in self.tree if any(inside(folder, p) for folder in self.roots)]
        return sorted({*own, *reached})

    @cached_property
    def sources(self) -> dict[Path, Source]:
        wanted = [p for p in self.paths if CODE.search(p.name) and not MINIFIED.search(p.name)]
        return {p: load(self.book.root, p) for p in wanted}

    @cached_property
    def packages(self) -> list[Source]:
        folders = upward(self.book.folder, self.book.root)
        found = [folder / "package.json" for folder in folders if (folder / "package.json").is_file()]
        return [load(self.book.root, p) for p in found]

    @cached_property
    def declared(self) -> set[str]:
        return declared_names(self.book.folder, self.book.root)

    @cached_property
    def addons(self) -> list[str]:
        return addons(self.book.main)

    def rel(self, path: Path) -> str:
        return rel(self.book.root, path)

    def in_config(self, path: Path) -> bool:
        return self.book.config is not None and inside(self.book.config, path)

    @cached_property
    def stories(self) -> dict[Path, Source]:
        return {p: s for p, s in self.sources.items() if STORY.search(p.name)}

    @cached_property
    def config(self) -> dict[Path, Source]:
        return {p: s for p, s in self.sources.items() if self.in_config(p)}

    @cached_property
    def mdx(self) -> list[Source]:
        return [load(self.book.root, p) for p in self.paths if p.suffix == ".mdx"]

    @cached_property
    def previews(self) -> list[Source]:
        return [s for p, s in self.config.items() if PREVIEW.fullmatch(p.name)]

    @cached_property
    def vitest_setup(self) -> list[Source]:
        if not any(VITEST_ADDON.match(name) for name in self.declared | set(self.addons)):
            return []
        named = {p for p in self.sources if SETUP_NAME.search(p.name)}
        for path, src in self.sources.items():
            if RUNNER_CONFIG.fullmatch(path.name):
                listed = [text for span in blocks(src, SETUP_FILES) for text in quoted(src, span)]
                named |= {normal(path.parent / text) for text in [*listed, *SETUP_FILE.findall(src.code)]}
        return [self.sources[p] for p in sorted(named) if p in self.sources]

    def files(self, name: str) -> list[Source]:
        main = [self.book.main] if self.book.main else []
        sets: dict[str, Callable[[], list[Source]]] = {
            "story": lambda: list(self.stories.values()),
            "svelte story": lambda: [s for p, s in self.stories.items() if p.suffix == ".svelte"],
            "test": lambda: [s for p, s in self.sources.items() if TEST.search(p.name)],
            "main": lambda: main,
            "preview": lambda: self.previews,
            "config": lambda: list(self.config.values()),
            "mdx": lambda: self.mdx,
            "code": lambda: list(self.sources.values()),
            "package": lambda: self.packages,
            "scripts": lambda: [only_scripts(src) for src in self.packages],
            "vitest setup": lambda: self.vitest_setup,
        }
        return sets[name]()
