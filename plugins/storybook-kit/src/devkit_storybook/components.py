from __future__ import annotations

import re
from collections.abc import Iterator
from pathlib import Path

from devkit_storybook.csf import has_play
from devkit_storybook.files import inside
from devkit_storybook.imports import Resolver
from devkit_storybook.jstext import Source
from devkit_storybook.project import STORY, Project
from devkit_storybook.rule import Hit

SUFFIXES = frozenset({".tsx", ".jsx", ".vue", ".svelte", ".astro"})
SCRIPTED = frozenset({".tsx", ".jsx"})
OTHER_ROLE = re.compile(r"\.(?:test|spec|cy|e2e|mock|mocks|fixture|fixtures)\.")
OTHER_FOLDERS = frozenset(
    {"pages", "routes", "layouts", "test", "tests", "e2e", "mocks", "fixtures", "__tests__", "__mocks__"}
)
PAGE_FILES = frozenset({"page", "layout"})
ROUTE_FILES = frozenset({"template", "loading", "error", "global-error", "not-found", "default", "route"})
MARKUP = re.compile(r"</|/>")
EXPORTS = re.compile(
    r"\bexport\s+(?:default\b|(?:async\s+)?(?:function|const|class|let|var)\s+[A-Z])|\bexport\s*\{[^{}]*\}(?!\s*from\b)"
)
NOT_A_COMPONENT = re.compile(r"<html\b|\b(?:createRoot|hydrateRoot)\(|\bReactDOM\.render\(")
HANDLER = re.compile(r"\bonClick\b|\bonclick\b|\bon:click\b|\s@click\b|<form\b|<input\b|<dialog\b")


def _other_role(project: Project, path: Path) -> bool:
    base = project.book.folder if inside(project.book.folder, path) else project.book.root
    folders = set(path.relative_to(base).parts[:-1])
    return bool(
        STORY.search(path.name)
        or OTHER_ROLE.search(path.name)
        or path.name.startswith("+")
        or path.stem in PAGE_FILES
        or (path.stem in ROUTE_FILES and "app" in folders)
        or folders & OTHER_FOLDERS
        or project.in_config(path)
    )


def is_component(path: Path, src: Source) -> bool:
    if path.suffix not in SUFFIXES or NOT_A_COMPONENT.search(src.mask):
        return False
    return path.suffix not in SCRIPTED or bool(MARKUP.search(src.mask) and EXPORTS.search(src.mask))


def components(project: Project) -> dict[Path, Source]:
    folders = project.roots or sorted({path.parent for path in project.stories})
    return {
        path: src
        for path, src in project.sources.items()
        if any(inside(folder, path) for folder in folders)
        and not _other_role(project, path)
        and is_component(path, src)
    }


def coverage(project: Project) -> dict[Path, list[Source]]:
    resolver = Resolver(project)
    out: dict[Path, list[Source]] = {path: [] for path in components(project)}
    for story, src in project.stories.items():
        direct = resolver.reached(story)
        helpers = [path for path in direct if path not in project.stories and _other_role(project, path)]
        for path in direct.union(*(resolver.reached(helper) for helper in helpers)):
            if path in out:
                out[path].append(src)
    return out


def without_story(project: Project) -> Iterator[Hit]:
    for path, stories in coverage(project).items():
        if not stories:
            yield Hit(project.rel(path), 1)


def without_play(project: Project) -> Iterator[Hit]:
    for path, stories in coverage(project).items():
        found = HANDLER.search(project.sources[path].mask)
        if stories and found and not any(has_play(src) for src in stories):
            names = ", ".join(sorted(src.rel for src in stories))
            yield Hit(project.rel(path), project.sources[path].line(found.start()), f"no play in {names}: ")
