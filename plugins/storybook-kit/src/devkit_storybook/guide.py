from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from devkit_storybook.csf import has_play, switched_off
from devkit_storybook.files import inside, read
from devkit_storybook.packages import scripts
from devkit_storybook.project import Project
from devkit_storybook.rules_quality import A11Y

VISUAL = re.compile(
    r"\b(?:toMatchScreenshot|toHaveScreenshot|storybook-addon-vis|chromatic)\b|@chromatic-com/storybook\b"
)
SCREENSHOT = re.compile(r"\b(?:toMatchScreenshot|toHaveScreenshot)\b")
RUNS_TESTS = re.compile(r"\bvitest\b|\btest-storybook\b|\bstorybook\s+(?:tools\s+)?test\b")
AUTODOCS = re.compile(r"[\"'`]autodocs[\"'`]")
CI_FILES = (
    ".github/workflows/*.yml",
    ".github/workflows/*.yaml",
    ".gitlab-ci.yml",
    ".circleci/config.yml",
    "azure-pipelines.yml",
    "bitbucket-pipelines.yml",
    "Jenkinsfile",
    "Makefile",
)
COMMENT = re.compile(r"(?:^|\s)#.*")
A11Y_ADDON, DOCS_ADDON = "@storybook/addon-a11y", "@storybook/addon-docs"


@dataclass(frozen=True)
class Item:
    name: str
    missing: Callable[[Project], str]


def _has_addon(project: Project, name: str) -> bool:
    return any(found == name or found.startswith(f"{name}/") for found in project.addons)


def _interaction(project: Project) -> str:
    return "" if any(has_play(src) for src in project.stories.values()) else "add a play function to a story"


def _accessibility(project: Project) -> str:
    level = any(switched_off(src, "error", A11Y) for src in project.previews)
    if not _has_addon(project, A11Y_ADDON):
        return f"add {A11Y_ADDON} and set a11y: {{ test: 'error' }} in the preview"
    return "" if level else "the addon is there, set a11y: { test: 'error' } in the preview"


def _visual(project: Project) -> str:
    texts = [src.code for name in ("story", "test", "package") for src in project.files(name)]
    if any(VISUAL.search(text) for text in texts) or any(SCREENSHOT.search(src.mask) for src in project.files("code")):
        return ""
    return "add toMatchScreenshot in a Vitest browser test, storybook-addon-vis or @chromatic-com/storybook"


def _ci(project: Project) -> str:
    root, folder = project.book.root, project.book.folder
    files = [path for base in (root, folder) for pattern in CI_FILES for path in sorted(base.glob(pattern))]
    commands = [*scripts(root).values(), *scripts(folder).values()]
    texts = [*commands, *(COMMENT.sub("", line) for path in files for line in read(path).splitlines())]
    if any(RUNS_TESTS.search(text) for text in texts):
        return ""
    return "run vitest --project=storybook in a workflow, a make target or a package script"


def _docs(project: Project) -> str:
    return "" if _has_addon(project, DOCS_ADDON) else f"add {DOCS_ADDON} to addons in main"


def _automatic(project: Project) -> str:
    texts = [*project.previews, *project.stories.values()]
    return "" if any(AUTODOCS.search(src.code) for src in texts) else "add tags: ['autodocs'] to the preview"


def _pages(project: Project) -> str:
    folders: list[Path] = project.roots or [project.book.folder]
    found = any(p.suffix == ".mdx" and any(inside(f, p) for f in folders) for p in project.paths)
    return "" if found else "add one .mdx page in a folder of the stories globs"


ITEMS = (
    Item("interaction tests", _interaction),
    Item("accessibility tests", _accessibility),
    Item("visual tests", _visual),
    Item("tests in CI", _ci),
    Item("docs addon", _docs),
    Item("automatic docs", _automatic),
    Item("MDX pages", _pages),
)


def guide(project: Project, place: str = "") -> tuple[list[str], int]:
    lines, still_open = [], 0
    for item in ITEMS:
        missing = item.missing(project)
        name = f"{item.name} in {place}" if place else item.name
        lines.append(f"guide: open {name}: {missing}" if missing else f"guide: done {name}")
        still_open += bool(missing)
    return lines, still_open
