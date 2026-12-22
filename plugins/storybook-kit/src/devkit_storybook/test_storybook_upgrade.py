from __future__ import annotations

from pathlib import Path

import pytest

from devkit_storybook import rules_upgrade
from devkit_storybook.audit import audit, projects
from devkit_storybook.conftest import MAIN, PACKAGES, Write, package

pytestmark = pytest.mark.req("SK-03")

STORY = "src/a.stories.tsx"
SVELTE = "src/a.stories.svelte"
PREVIEW = ".storybook/preview.ts"
MANAGER = ".storybook/manager.ts"
CONFIG = ".storybook/main.ts"
MANIFEST = "package.json"
SETUP = ".storybook/vitest.setup.ts"


def _script(command: str) -> str:
    return package(PACKAGES, {"storybook": command})


def _with(name: str) -> str:
    return package({**PACKAGES, name: "1.0.0"})


def _rules(root: Path) -> list[tuple[str, str]]:
    return [(f.rule, f.level) for f in audit(projects(root), "upgrade")]


HITS = [
    ("UP-01", MANIFEST, _with("@storybook/test-runner")),
    ("UP-02", MANIFEST, _with("@storybook/preset-create-react-app")),
    ("UP-03", CONFIG, MAIN.replace("@storybook/addon-docs", "@storybook/addon-svelte-csf")),
    ("UP-04", SVELTE, "<Meta title='a' />"),
    ("UP-04", SVELTE, "<Story name='A' let:args />"),
    ("UP-05", STORY, "export const A = { parameters: { sveltekit_experimental: {} } };"),
    ("UP-06", "src/Nav.svelte", "<script>import { page } from '$app/stores';</script>"),
    ("UP-07", MANAGER, "import { types } from 'storybook/manager-api';\nadd({ type: types.TAB });"),
    ("UP-08", MANAGER, "addons.setConfig({ theme, panelPosition: 'right' });"),
    ("UP-08", MANAGER, "addons.setConfig({\n  sidebar: { a: 1 },\n  enableShortcuts: false,\n});"),
    ("UP-09", MANAGER, "api.experimental_setFilter('a', () => true);"),
    ("UP-10", CONFIG, MAIN.replace("stories:", "tags: { a: { excludeFromSidebar: true } }, stories:")),
    ("UP-11", STORY, "export const A = { parameters: { viewport: { defaultViewport: 'mobile1' } } };"),
    ("UP-12", PREVIEW, "export default { parameters: { componentSubtitle: 'x' } };"),
    ("UP-13", PREVIEW, "export default { parameters: { options: { storySort: { order: [] } } } };"),
    ("UP-14", PREVIEW, "import { useThemeParameters } from '@storybook/addon-themes';"),
    ("UP-15", SETUP, "setProjectAnnotations([preview]);"),
    ("UP-16", MANAGER, "import { parse } from 'storybook/internal/babel';"),
    ("UP-17", MANIFEST, _script("storybook dev -p 6006 --no-open")),
    ("UP-18", MANIFEST, _script("npx storybook@latest ai setup")),
    ("UP-19", CONFIG, MAIN.replace("stories:", "features: { changeDetection: true }, stories:")),
    ("UP-20", PREVIEW, "export const globalTypes = { theme: { defaultValue: 'light' } };"),
    ("UP-21", STORY, "Primary.story = { name: 'x' };"),
    ("UP-21", STORY, "Primary.story.parameters = {};"),
    ("UP-22", MANIFEST, _with("@storybook/nextjs")),
]

NEAR = [
    ("UP-01", MANIFEST, _with("@storybook/test-runner-x")),
    ("UP-02", MANIFEST, _with("@storybook/react-webpack5")),
    ("UP-03", CONFIG, MAIN + "// '@storybook/addon-svelte-csf'\n"),
    ("UP-04", SVELTE, "<script module>const { Story } = defineMeta({});</script><Story name='A' {template} />"),
    ("UP-04", "src/Page.svelte", "<Meta title='a' />"),
    ("UP-05", STORY, "export const A = { parameters: { sveltekit: {} } };"),
    ("UP-06", "src/Nav.svelte", "<script>import { page } from '$app/state';</script>"),
    ("UP-07", MANAGER, "import { types } from 'storybook/manager-api';\nadd({ type: types.PANEL });"),
    ("UP-07", "src/keys.ts", "const key = types.TAB;"),
    ("UP-08", MANAGER, "addons.setConfig({ layout: { panelPosition: 'right' }, ui: { enableShortcuts: false } });"),
    ("UP-09", MANAGER, "api.setFilter('a', () => true);"),
    ("UP-10", CONFIG, MAIN.replace("stories:", "tags: { a: { hideFromSidebar: true } }, stories:")),
    ("UP-11", STORY, "export const A = { globals: { viewport: { value: 'mobile1' } } };"),
    ("UP-12", PREVIEW, "export default { parameters: { docs: { subtitle: 'x' } } };"),
    ("UP-13", CONFIG, MAIN.replace("stories:", "storySorts: [{ order: [] }], stories:")),
    ("UP-14", PREVIEW, "const theme = context.parameters.themes;"),
    ("UP-15", "src/portable.test.ts", "setProjectAnnotations([preview]);"),
    ("UP-16", MANAGER, "import { loadCsf } from 'storybook/internal/csf-tools';"),
    ("UP-17", MANIFEST, _script("vite --no-open && storybook dev")),
    ("UP-18", MANIFEST, _script("storybook skills setup")),
    ("UP-19", CONFIG, MAIN.replace("stories:", "features: { docgenServer: true }, stories:")),
    (
        "UP-20",
        PREVIEW,
        "export const globalTypes = { theme: {} };\nexport const argTypes = { a: { defaultValue: 1 } };",
    ),
    ("UP-21", STORY, "const same = Primary.story === other;"),
    ("UP-22", MANIFEST, _with("@storybook/nextjs-vite")),
]


@pytest.mark.parametrize(("rule", "path", "text"), HITS)
def test_a_removed_api_is_found_in_its_file(site: Write, rule: str, path: str, text: str) -> None:
    extra = {MANIFEST: _with("@storybook/addon-vitest")} if rule == "UP-15" else {}
    level = "LOW" if rule == "UP-22" else "HIGH"
    found = audit(projects(site({**extra, path: text})), "upgrade")
    assert [(f.rule, f.level) for f in found] == [(rule, level)]
    assert found[0].path == path


@pytest.mark.parametrize(("rule", "path", "text"), NEAR)
def test_the_new_form_gives_no_finding(site: Write, rule: str, path: str, text: str) -> None:
    extra = {MANIFEST: _with("@storybook/addon-vitest")} if rule == "UP-15" else {}
    assert _rules(site({**extra, path: text})) == []


def test_each_rule_has_a_hit_case_and_a_near_miss_case() -> None:
    ids = {rule.id for rule in rules_upgrade.RULES}
    assert {case[0] for case in HITS} == ids
    assert {case[0] for case in NEAR} == ids


def test_project_annotations_are_fine_without_the_vitest_addon(site: Write) -> None:
    assert _rules(site({"vitest.setup.ts": "setProjectAnnotations([preview]);"})) == []


def test_a_setup_file_with_another_name_is_found_through_the_runner_config(site: Write) -> None:
    files = {
        MANIFEST: _with("@storybook/addon-vitest"),
        "vitest.config.ts": "export default { test: { setupFiles: ['./test/start.ts'] } };",
        "test/start.ts": "setProjectAnnotations([preview]);",
    }
    assert _rules(site(files)) == [("UP-15", "HIGH")]
