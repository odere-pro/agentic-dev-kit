from __future__ import annotations

from pathlib import Path

import pytest

from devkit_storybook import (
    books,
    components,
    csf,
    files,
    guide,
    imports,
    packages,
    project,
    project_rules,
    record,
    rule,
)
from devkit_storybook.conftest import MAIN, PACKAGES, Write, package
from devkit_storybook.jstext import source

pytestmark = pytest.mark.req("SK-01")


def _project(root: Path) -> project.Project:
    return project.Project(books.find(root)[0], tuple(files.tree(root)))


@pytest.mark.parametrize(
    ("text", "found"),
    [
        ("export const A = { play: async () => {} };", True),
        ("export const A = { async play({ canvas }) {} };", True),
        ("A.play = async () => {};", True),
        ("A.test('opens', async () => {});", True),
        ("<Story name='A' play={open} />", True),
        ("await video.play();", False),
        ("export const A = { autoplay: true, text: 'play: x' };", False),
    ],
)
def test_a_play_function_is_known_in_each_form(text: str, found: bool) -> None:
    assert csf.has_play(source("a.stories.tsx", text)) is found


@pytest.mark.parametrize(
    ("name", "text", "found"),
    [
        ("Card.tsx", "export default () => <b>x</b>;", True),
        ("Card.tsx", "const Card = () => <b />;\nexport { Card };", True),
        ("main.tsx", "export const App = 1; createRoot(el).render(<App />);", False),
        ("Card.ts", "export const Card = () => null;", False),
        ("Card.svelte", "<b>x</b>", True),
        ("Shell.astro", "<html><slot /></html>", False),
    ],
)
def test_a_component_file_has_markup_and_an_export(name: str, text: str, found: bool) -> None:
    assert components.is_component(Path(name), source(name, text)) is found


@pytest.mark.parametrize(
    ("spec", "name"),
    [("@a/b/c", "@a/b"), ("a/b", "a"), ("a", "a")],
)
def test_a_subpath_belongs_to_its_package(spec: str, name: str) -> None:
    assert imports.package_name(spec) == name


def test_a_type_import_and_a_dynamic_import_are_read() -> None:
    src = source("a.ts", "import type { A } from './a';\nconst b = import('./b');\n// import c from './c'\n")
    assert [item.spec for item in imports.imports(src)] == ["./a", "./b"]


def test_a_broken_package_file_declares_nothing(write: Write) -> None:
    root = write({"package.json": "{", "a/package.json": '["x"]'})
    assert packages.dependencies(root) == {}
    assert packages.dependencies(root / "a") == {}


@pytest.mark.parametrize(
    ("text", "exact", "parts"),
    [("11.0.8", True, (11, 0, 8)), ("v11.0.8", True, (11, 0, 8)), ("~11.0", False, (11, 0)), ("next", False, ())],
)
def test_a_range_is_not_an_exact_version(text: str, exact: bool, parts: tuple[int, ...]) -> None:
    found = packages.Version(text, False)
    assert (found.exact, found.numbers) == (exact, parts)


def test_a_file_above_the_limit_reads_as_empty(write: Write, monkeypatch: pytest.MonkeyPatch) -> None:
    root = write({"a.ts": "12345"})
    assert files.read(root / "a.ts") == "12345"
    monkeypatch.setattr(files, "MAX_BYTES", 4)
    assert files.read(root / "a.ts") == ""
    assert files.read(root / "gone.ts") == ""


def test_a_project_puts_each_file_in_its_set(site: Write) -> None:
    root = site({"src/a.stories.tsx": "", "src/a.test.tsx": "", "src/a.d.ts": "", "src/a.min.js": "", "src/a.mdx": ""})
    found = _project(root)
    names = {name: [src.rel for src in found.files(name)] for name in ("story", "test", "mdx", "preview", "code")}
    assert names == {
        "story": ["src/a.stories.tsx"],
        "test": ["src/a.test.tsx"],
        "mdx": ["src/a.mdx"],
        "preview": [".storybook/preview.ts"],
        "code": [".storybook/main.ts", ".storybook/preview.ts", "src/a.stories.tsx", "src/a.test.tsx"],
    }


def test_the_scripts_set_hides_the_rest_of_the_package_file(site: Write) -> None:
    root = site({"package.json": package({**PACKAGES, "left": "1"}, {"a": "run right"})})
    code = _project(root).files("scripts")[0].code
    assert "right" in code
    assert "left" not in code


def test_the_guide_counts_the_open_items(site: Write) -> None:
    lines, still_open = guide.guide(_project(site({})), "ui")
    assert still_open == sum(row.startswith("guide: open ") for row in lines) == 4
    assert "guide: done docs addon in ui" in lines


def test_a_story_word_in_the_body_of_a_skill_is_not_enough(site: Write) -> None:
    skill = "---\nname: log\n---\nstorybook\n"
    root = site({".claude/skills/log/SKILL.md": skill, ".claude/skills/bare/SKILL.md": "story"})
    assert project_rules.project_rules(books.find(root)[0]) == []


def test_a_short_version_is_compared_with_zeros(write: Write) -> None:
    path = write({"s.toml": '[record]\nstorybook = "11.0"\n'}) / "s.toml"
    assert record.compare(path, packages.Version("11.0.0", True)) == "11.0, same version"
    assert record.compare(path, packages.Version("11.0.1", True)) == f"11.0, {record.NEWER}"


def test_findings_sort_by_level_then_rule_then_place() -> None:
    rows = [("LOW", "A", "a", 1), ("HIGH", "B", "b", 10), ("HIGH", "B", "b", 9), ("MEDIUM", "A", "a", 1)]
    found = sorted((rule.Finding(*row, "x") for row in rows), key=lambda f: f.order)
    assert [f.text() for f in found] == ["HIGH B b:9 x", "HIGH B b:10 x", "MEDIUM A a:1 x", "LOW A a:1 x"]


def test_a_main_file_with_a_variable_for_the_stories_has_no_roots(site: Write) -> None:
    root = site({".storybook/main.ts": MAIN.replace("['../src/**/*.mdx', '../src/**/*.stories.tsx']", "globs")})
    assert books.story_roots(books.find(root)[0]) == []
