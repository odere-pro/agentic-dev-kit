from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterator
from pathlib import Path

from devkit_storybook.components import without_play, without_story
from devkit_storybook.csf import global_exports, literal_exports, switched_off, title_bars
from devkit_storybook.imports import package_name
from devkit_storybook.jstext import Source
from devkit_storybook.project import Project
from devkit_storybook.rule import HIGH, LOW, MEDIUM, QUALITY, Hit, Rule

A11Y = re.compile(r"\ba11y[\"']?\s*[:=]\s*\{")
ADDRESS = r"https?://(\[[\d:a-f]+\]|[^/\"'`\s:?#)]+)"
LOADS = re.compile(
    rf"\b(\w*(?:src|url|poster)|href)[\"']?\s*[=:]\s*\{{?\s*[\"'`]{ADDRESS}"
    rf"|\bfetch\(\s*[\"'`]{ADDRESS}|\burl\(\s*[\"']?{ADDRESS}",
    re.IGNORECASE,
)
LOCAL = re.compile(r"(?:.+\.)?localhost|127(?:\.\d+){3}|0\.0\.0\.0|\[::1?\]")
EXAMPLE = re.compile(r"(?:.+\.)?example\.(?:com|org|net)|example")
DESIGN_HOST = re.compile(r"(?:.+\.)?figma\.com")
PLATFORM_IMAGE = re.compile(r"(.+)-(darwin|win32)\.png")
ROOT_STYLE = re.compile(
    r"\b(?:canvasElement|document\.body|document\.documentElement)\.style(?:\.setProperty\(|\.\w+\s*=(?!=))"
)
CLEANUP = re.compile(r"\bbeforeEach\b")
PATH_ADDON = re.compile(r"[./]|file:|[A-Za-z]:\\")


def network(src: Source) -> Iterator[int]:
    for found in LOADS.finditer(src.code):
        host = (found.group(2) or found.group(3) or found.group(4)).lower()
        link = (found.group(1) or "").lower() == "href"
        if LOCAL.fullmatch(host) or DESIGN_HOST.fullmatch(host) or (link and EXAMPLE.fullmatch(host)):
            continue
        yield found.start()


def a11y_off(src: Source) -> list[int]:
    return switched_off(src, "off", A11Y)


def one_platform(project: Project) -> Iterator[Hit]:
    alone: dict[Path, list[Path]] = defaultdict(list)
    names = set(project.paths)
    for path in project.paths:
        found = PLATFORM_IMAGE.fullmatch(path.name)
        if found and path.with_name(f"{found.group(1)}-linux.png") not in names:
            alone[path.parent].append(path)
    for paths in alone.values():
        more = f"{len(paths)} images in this folder: " if len(paths) > 1 else ""
        yield Hit(project.rel(paths[0]), 1, more)


def unlisted_addons(project: Project) -> Iterator[Hit]:
    main = project.book.main
    for name in project.addons if main else []:
        if main and not PATH_ADDON.match(name) and package_name(name) not in project.declared:
            yield Hit(main.rel, main.line(main.code.find(name)), f"{package_name(name)}: ")


def lasting_style(project: Project) -> Iterator[Hit]:
    if any(CLEANUP.search(src.mask) for src in project.previews):
        return
    for src in project.stories.values():
        found = ROOT_STYLE.search(src.mask)
        if found and not CLEANUP.search(src.mask):
            yield Hit(src.rel, src.line(found.start()))


RULES = (
    Rule(
        "QA-01",
        MEDIUM,
        QUALITY,
        (),
        "no story file imports this component: add a story file next to it",
        scan=without_story,
    ),
    Rule(
        "QA-02",
        HIGH,
        QUALITY,
        ("story", "config"),
        "the accessibility test is off: remove the line and correct the fault, or use test: 'todo' for a short time",
        check=a11y_off,
    ),
    Rule(
        "QA-03",
        MEDIUM,
        QUALITY,
        ("story",),
        "a fixed sleep makes the test slow and not stable: wait with findBy or waitFor",
        pattern=re.compile(r"\b(?:setTimeout|waitForTimeout|sleep|delay)\("),
        in_strings=False,
    ),
    Rule(
        "QA-04",
        MEDIUM,
        QUALITY,
        ("story",),
        "this value changes at each run: use a fixed value, or mock the clock in beforeEach",
        pattern=re.compile(r"\bMath\.random\(|\bDate\.now\(|\bnew\s+Date\(\s*\)|\bnew\s+Date\b(?!\s*\()"),
        in_strings=False,
    ),
    Rule(
        "QA-05",
        MEDIUM,
        QUALITY,
        ("story",),
        "the story loads from the network: use a local file from staticDirs, or a mock",
        check=network,
    ),
    Rule(
        "QA-06",
        LOW,
        QUALITY,
        ("story",),
        "use canvas from the play context, not within(canvasElement)",
        pattern=re.compile(r"\bwithin\(\s*canvasElement\s*\)"),
        in_strings=False,
    ),
    Rule(
        "QA-07",
        LOW,
        QUALITY,
        ("story",),
        "the story has the name of a JavaScript global and hides it in the file: rename the export and set name",
        check=global_exports,
    ),
    Rule(
        "QA-08",
        MEDIUM,
        QUALITY,
        ("story",),
        "this export is not a story and breaks the import of the file: remove export, or add excludeStories",
        check=literal_exports,
    ),
    Rule("QA-09", LOW, QUALITY, ("story",), "use / and not | to group stories in title", check=title_bars),
    Rule(
        "QA-10",
        MEDIUM,
        QUALITY,
        ("story", "preview"),
        "the tag !test keeps the story out of the tests: remove the tag, or write the reason in the pull request",
        pattern=re.compile(r"[\"'`]!test[\"'`]"),
    ),
    Rule(
        "QA-11",
        MEDIUM,
        QUALITY,
        (),
        "the component handles events, add a play function that uses it",
        scan=without_play,
    ),
    Rule(
        "QA-12",
        MEDIUM,
        QUALITY,
        (),
        "this snapshot has no -linux.png next to it: make the images on the platform of the CI",
        scan=one_platform,
    ),
    Rule(
        "QA-13",
        MEDIUM,
        QUALITY,
        (),
        "this addon is in main but not in package.json: install it, or remove it from addons",
        scan=unlisted_addons,
    ),
    Rule(
        "QA-14",
        MEDIUM,
        QUALITY,
        (),
        "this style stays on the next story in the browser: restore it in a function that beforeEach returns",
        scan=lasting_style,
    ),
)
