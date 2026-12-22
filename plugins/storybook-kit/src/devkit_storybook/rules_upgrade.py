from __future__ import annotations

import re

from devkit_storybook.jstext import Source, blocks, fields
from devkit_storybook.rule import HIGH, LOW, UPGRADE, Rule

SET_CONFIG = re.compile(r"\bsetConfig\(\s*\{")
LAYOUT_KEYS = frozenset(
    {
        "showNav",
        "showPanel",
        "panelPosition",
        "navSize",
        "bottomPanelHeight",
        "rightPanelWidth",
        "enableShortcuts",
        "showToolbar",
    }
)
GLOBAL_TYPES = re.compile(r"\bglobalTypes\s*[:=]\s*\{")
DEFAULT_VALUE = re.compile(r"\bdefaultValue\b")
TAB = re.compile(r"\b(?:types|Addon_TypesEnum)\.TAB\b")
SETTINGS = ("config", "story", "mdx")


def layout_keys(src: Source) -> list[int]:
    return [
        span[0]
        for start, _ in blocks(src, SET_CONFIG)
        for name, span in fields(src, start).items()
        if name in LAYOUT_KEYS
    ]


def global_defaults(src: Source) -> list[int]:
    spans = blocks(src, GLOBAL_TYPES)
    return [found.start() for span in spans for found in DEFAULT_VALUE.finditer(src.code, *span)]


def tabs(src: Source) -> list[int]:
    return [found.start() for found in TAB.finditer(src.code)] if "manager-api" in src.code else []


def _rule(number: int, files: tuple[str, ...], pattern: str, message: str, level: str = HIGH) -> Rule:
    return Rule(f"UP-{number:02d}", level, UPGRADE, files, message, pattern=re.compile(pattern))


RULES = (
    _rule(
        1,
        ("package", "config"),
        r"@storybook/test-runner(?![\w-])",
        "the test runner does not work with Storybook 11 and blocks the upgrade: use @storybook/addon-vitest",
    ),
    _rule(
        2,
        ("package", "main"),
        r"@storybook/preset-create-react-app(?![\w-])",
        "the Create React App preset is gone and blocks the upgrade: use @storybook/react-vite",
    ),
    _rule(
        3,
        ("package", "main", "story"),
        r"@storybook/addon-svelte-csf(?![\w-])",
        "Svelte CSF is built in and Storybook 11 does not start with this addon: "
        "import defineMeta from the framework package and remove the addon",
    ),
    _rule(
        4,
        ("svelte story",),
        r"<Meta\b|<Template\b|\blet:args\b|\blet:context\b|\blegacyTemplate\b",
        "the legacy Svelte CSF syntax is gone: use defineMeta and a snippet with (args, context)",
    ),
    _rule(
        5,
        ("code", "mdx"),
        r"\bsveltekit_experimental\b",
        "this parameter is gone and the story fails: set the mocks of $app modules in beforeEach",
    ),
    _rule(
        6, ("code",), r"\$app/stores\b", "SvelteKit 3 has no $app/stores and Storybook does not mock it: use $app/state"
    ),
    Rule(
        "UP-07",
        HIGH,
        UPGRADE,
        ("code",),
        "an addon tab is not rendered: use types.PANEL with render: ({ active }) => ...",
        check=tabs,
    ),
    Rule(
        "UP-08",
        HIGH,
        UPGRADE,
        ("code",),
        "a top-level layout key of setConfig has no effect: put it in layout, or enableShortcuts in ui",
        check=layout_keys,
    ),
    _rule(
        9,
        ("code",),
        r"\bexperimental_setFilter\b",
        "this function is gone: use api.setFilter or api.setFilters",
    ),
    _rule(
        10,
        ("config", "story"),
        r"\bexcludeFrom(?:Sidebar|DocsStories)\b",
        "this tag option has a new name: use hideFromSidebar or hideFromAutodocs",
    ),
    _rule(
        11,
        SETTINGS,
        r"\bdefaultViewport\b",
        "this parameter is gone and has no effect: use globals.viewport.value, or initialGlobals in the preview",
    ),
    _rule(12, SETTINGS, r"\bcomponentSubtitle\b", "this parameter is gone: use parameters.docs.subtitle"),
    _rule(13, ("preview",), r"\bstorySort\b", "the preview storySort is not read: use storySorts in main"),
    _rule(
        14,
        ("code",),
        r"\buseThemeParameters\b",
        "this export of @storybook/addon-themes is gone: read context.parameters.themes",
    ),
    _rule(
        15,
        ("vitest setup",),
        r"\bsetProjectAnnotations\b",
        "the Vitest addon stops on this call in a setup file: delete it and keep the annotations in the preview",
    ),
    _rule(
        16,
        ("code",),
        r"\bstorybook/internal/babel\b",
        "this entry point is gone: use your own @babel packages or storybook/internal/csf-tools",
    ),
    _rule(
        17,
        ("scripts",),
        r"\bstorybook\b[^\"\n]*?\s--no-open\b",
        "--no-open is gone: remove it, because storybook dev does not open a browser now",
    ),
    _rule(
        18,
        ("scripts",),
        r"\b(?:storybook|sb)(?:@[\w.^~-]+)?\s+ai\b",
        "the command storybook ai is gone: use storybook skills setup, or storybook tools",
    ),
    _rule(
        19,
        ("main",),
        r"\b(?:experimentalReview|changeDetection)\b",
        "this feature flag is gone and the feature is always on: delete the flag",
    ),
    Rule(
        "UP-20",
        HIGH,
        UPGRADE,
        ("preview",),
        "defaultValue of globalTypes is not read: put the value in initialGlobals",
        check=global_defaults,
    ),
    _rule(
        21,
        ("story",),
        r"\b[A-Z]\w*\.story\s*=(?!=)|\b[A-Z]\w*\.story\.(?:name|parameters|decorators)\b",
        "the .story annotations are not read: set storyName, parameters or decorators on the story",
    ),
    _rule(
        22,
        ("package", "main", "preview", "story"),
        r"@storybook/nextjs(?![\w-])",
        "the webpack framework for Next.js is deprecated and goes in Storybook 12: use @storybook/nextjs-vite",
        LOW,
    ),
)
