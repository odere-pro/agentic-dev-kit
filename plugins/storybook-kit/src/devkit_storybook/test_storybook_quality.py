from __future__ import annotations

import pytest

from devkit_storybook import rules_quality
from devkit_storybook.audit import audit, projects
from devkit_storybook.conftest import MAIN, PACKAGES, PREVIEW, Write, package

pytestmark = pytest.mark.req("SK-04")

STORY = "src/a.stories.tsx"
META = "import { Card } from './Card';\nexport default { component: Card };\n"
CARD = "export function Card() { return <section>card</section>; }\n"
BUTTON = "export function Button() { return <button onClick={go}>go</button>; }\n"
BUTTON_META = "import { Button } from './Button';\nexport default { component: Button };\n"
PLAY = "export const A = { play: async () => {} };"
Files = dict[str, str]


def _story(text: str) -> Files:
    return {STORY: text}


HITS: list[tuple[str, Files, str]] = [
    ("QA-01", {"src/Card.tsx": CARD}, "src/Card.tsx:1"),
    ("QA-01", {"src/Card.vue": "<template><b /></template>"}, "src/Card.vue:1"),
    ("QA-02", _story("export const A = { parameters: { a11y: { test: 'off' } } };"), f"{STORY}:1"),
    (
        "QA-02",
        {".storybook/preview.ts": "export default {\n parameters: { a11y: { options: {}, test: 'off' } } };"},
        ".storybook/preview.ts:2",
    ),
    ("QA-03", _story("play: await new Promise((r) =>\n  setTimeout(r, 500));"), f"{STORY}:2"),
    ("QA-03", _story("await page.waitForTimeout(100);"), f"{STORY}:1"),
    ("QA-04", _story("export const A = { args: { id: Math.random() } };"), f"{STORY}:1"),
    ("QA-04", _story("export const A = { args: { at: new Date() } };"), f"{STORY}:1"),
    ("QA-05", _story("export const A = { args: { imageUrl: 'https://cdn.site.test/a.png' } };"), f"{STORY}:1"),
    ("QA-05", _story('const A = () => <img src="https://example.com/a.png" />;'), f"{STORY}:1"),
    ("QA-05", _story("await fetch(`https://api.site.test/v1`);"), f"{STORY}:1"),
    ("QA-06", _story("const canvas = within(canvasElement);"), f"{STORY}:1"),
    ("QA-07", _story("export const Error = {};"), f"{STORY}:1"),
    ("QA-07", _story("const E = {};\nexport { E as Map };"), f"{STORY}:2"),
    ("QA-08", _story("export const rows: string[] = ['a'];"), f"{STORY}:1"),
    ("QA-08", _story("export const helper = 3;"), f"{STORY}:1"),
    ("QA-09", _story("const meta = { title: 'Forms|Input' };\nexport default meta;"), f"{STORY}:1"),
    ("QA-10", _story("export const A = { tags: ['!test'] };"), f"{STORY}:1"),
    (
        "QA-11",
        {"src/Button.tsx": BUTTON, "src/Button.stories.tsx": BUTTON_META + "export const A = {};"},
        "src/Button.tsx:1",
    ),
    ("QA-12", {"src/shots/a-chromium-darwin.png": ""}, "src/shots/a-chromium-darwin.png:1"),
    ("QA-13", {".storybook/main.ts": MAIN.replace("addon-docs", "addon-themes")}, ".storybook/main.ts:4"),
    ("QA-14", _story("play: ({ canvasElement }) => {\n  canvasElement.style.inlineSize = '320px';\n}"), f"{STORY}:2"),
    ("QA-14", _story("document.body.style.setProperty('color', 'red');"), f"{STORY}:1"),
]

NEAR: list[tuple[str, Files]] = [
    ("QA-01", {"src/Card.tsx": CARD, STORY: META}),
    ("QA-01", {"src/Card.test.tsx": CARD, "src/pages/Home.tsx": CARD, "src/layout.tsx": CARD, "lib/Card.tsx": CARD}),
    ("QA-01", {"src/theme.tsx": "export const theme = { gap: 4 };", "src/Hook.tsx": "export function useX() {}"}),
    ("QA-01", {"src/index.tsx": "export * from './card';", "src/Shell.astro": "<html><slot /></html>"}),
    ("QA-02", _story("export const A = { parameters: { a11y: { test: 'todo' }, x: { test: 'off' } } };")),
    ("QA-03", _story("export const A = { args: { delay: 10, text: 'sleep(1)' } }; // sleep(2)")),
    ("QA-04", _story("export const A = { args: { at: new Date('2026-01-01') } };")),
    ("QA-05", _story("const A = () => <a href='https://example.com/x' data-src='/a.png'>x</a>;")),
    ("QA-05", _story("await fetch('http://localhost:6006/a.json'); const note = 'https://site.test';")),
    ("QA-06", _story("const dialog = within(canvas.getByRole('dialog'));")),
    ("QA-07", _story("export const ErrorState = {};\nconst Map = 1;")),
    ("QA-08", _story("export const A = { args: {} };\nexport const __namedExportsOrder = ['A'];\nconst n = 3;")),
    ("QA-08", _story("export default { excludeStories: ['rows'] };\nexport const rows = ['a'];")),
    ("QA-09", _story("const meta = { title: 'Forms/Input', args: { title: 'a | b' } };\nexport default meta;")),
    ("QA-10", _story("export const A = { tags: ['test', '!dev'] };")),
    ("QA-11", {"src/Button.tsx": BUTTON, "src/Button.stories.tsx": BUTTON_META + PLAY}),
    ("QA-11", {"src/Card.tsx": CARD, STORY: META}),
    ("QA-12", {"src/shots/a-darwin.png": "", "src/shots/a-linux.png": "", "src/shots/win32.png": ""}),
    ("QA-13", {".storybook/main.ts": MAIN.replace("'@storybook/addon-docs'", "'./local.ts'")}),
    ("QA-14", _story("beforeEach: () => () => reset();\ncanvasElement.style.color = 'red';")),
    (
        "QA-14",
        _story("await expect(canvasElement.style.color).toBe('red'); if (canvasElement.style.color === 'red') {}"),
    ),
    (
        "QA-14",
        {
            STORY: "canvasElement.style.color = 'red';",
            ".storybook/preview.ts": PREVIEW + "export const beforeEach = () => reset;",
        },
    ),
    (
        "QA-13",
        {
            ".storybook/main.ts": MAIN.replace("addon-docs", "addon-themes/preset"),
            "package.json": package({**PACKAGES, "@storybook/addon-themes": "11.0.8"}),
        },
    ),
]


@pytest.mark.parametrize(("rule", "files", "place"), HITS)
def test_a_fault_gives_one_finding_at_its_place(site: Write, rule: str, files: Files, place: str) -> None:
    found = audit(projects(site(files)), "quality")
    levels = {r.id: r.level for r in rules_quality.RULES}
    assert [(f.rule, f.level, f"{f.path}:{f.line}") for f in found] == [(rule, levels[rule], place)]


@pytest.mark.parametrize(("rule", "files"), NEAR)
def test_a_near_miss_gives_no_finding(site: Write, rule: str, files: Files) -> None:
    assert [f.text() for f in audit(projects(site(files)), "quality")] == [], rule


def test_each_rule_has_a_hit_case_and_a_near_miss_case() -> None:
    ids = {rule.id for rule in rules_quality.RULES}
    assert {case[0] for case in HITS} == ids
    assert {case[0] for case in NEAR} == ids


@pytest.mark.parametrize(
    "files",
    [
        {STORY: "import Card from '@/ui/Card';"},
        {STORY: "import { Card } from './ui';", "src/ui/index.ts": "export { Card } from './Card';"},
        {STORY: "import { Card } from './ui';", "src/ui/index.ts": "export * from './Card';"},
        {STORY: "import { Card } from './ui/Card.js';"},
        {STORY: "const Card = lazy(() => import('./ui/Card'));"},
        {STORY: "import Frame from './test/Frame';", "src/test/Frame.tsx": "import { Card } from '../ui/Card';"},
        {STORY: "import * as Ui from './ui';", "src/ui/index.ts": "import Card from './Card';\nexport { Card };"},
    ],
)
def test_a_story_reaches_a_component_through_each_import_form(site: Write, files: Files) -> None:
    root = site({"src/ui/Card.tsx": CARD, **files})
    assert [f.text() for f in audit(projects(root), "quality")] == []


@pytest.mark.parametrize(
    "files",
    [
        {STORY: "import { Badge } from './ui';", "src/ui/index.ts": "export { Card } from './Card';"},
        {STORY: "import { Card } from 'react';"},
        {STORY: "import { Card } from './Card';"},
        {
            STORY: "import { x } from './shared';",
            "src/shared.ts": "import { Card } from './ui/Card';\nexport const x = 1;",
        },
    ],
)
def test_a_story_of_another_component_does_not_count(site: Write, files: Files) -> None:
    root = site({"src/ui/Card.tsx": CARD, **files})
    assert [f.rule for f in audit(projects(root), "quality")] == ["QA-01"]


def test_images_of_one_folder_give_one_finding(site: Write) -> None:
    root = site({"src/shots/a-darwin.png": "", "src/shots/b-darwin.png": ""})
    found = audit(projects(root), "quality")
    assert [f.path for f in found] == ["src/shots/a-darwin.png"]
    assert "2 images" in found[0].message
