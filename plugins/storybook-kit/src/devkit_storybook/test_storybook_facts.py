from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

from devkit_storybook import facts
from devkit_storybook.books import addons, framework, story_globs
from devkit_storybook.conftest import MAIN, PACKAGES, Install, Write, package
from devkit_storybook.jstext import source

pytestmark = pytest.mark.req("SK-02")

RECORD = '[record]\nstorybook = "11.0.8"\nread = "2026-12-22"\ndocs = "https://example.com/guide"\n'
SKILL = "---\nname: x\ndescription: {}\n---\nbody\n"
Run = Callable[..., tuple[int, str]]


@pytest.fixture
def run(tmp_path: Path, tmp_path_factory: pytest.TempPathFactory, capsys: pytest.CaptureFixture[str]) -> Run:
    record = tmp_path_factory.mktemp("record") / "sources.toml"
    record.write_text(RECORD, encoding="utf-8")

    def _run(*args: str) -> tuple[int, str]:
        code = facts.main(["--root", str(tmp_path), "--record", str(record), *args])
        return code, capsys.readouterr().out

    return _run


def _line(out: str, key: str) -> str:
    return next(row.split(": ", 1)[1] for row in out.splitlines() if row.strip().startswith(f"{key}: "))


def test_a_monorepo_storybook_prints_the_whole_block(write: Write, install: Install, run: Run) -> None:
    write(
        {
            "package.json": package({"typescript": "~5.9.0"}),
            "AGENTS.md": "rules",
            "packages/ui/AGENTS.md": "rules",
            "packages/ui/package.json": package({**PACKAGES, "vite": "^8.0.0", "vitest": "^5.0.0"}),
            "packages/ui/.storybook/main.ts": MAIN,
        }
    )
    install("", {**PACKAGES, "vite": "8.4.5", "vitest": "5.1.2", "typescript": "5.9.3"})
    install("packages/ui", {"@storybook/addon-a11y": "11.0.7"})

    code, out = run()

    assert code == 1
    assert out == (
        "storybook: packages/ui\n"
        "  version: 11.0.8 (installed)\n"
        "  config: packages/ui/.storybook\n"
        "  framework: @storybook/react-vite 11.0.8 (core)\n"
        "  addons: @storybook/addon-a11y, @storybook/addon-docs\n"
        "  tools: vite 8.4.5, vitest 5.1.2, typescript 5.9.3\n"
        "  mismatch: @storybook/addon-a11y 11.0.7\n"
        "  built-in skills: npx storybook skills <id>\n"
        "  record: 11.0.8, same version\n"
        "  read: references/react.md\n"
        "  project rules: AGENTS.md, packages/ui/AGENTS.md\n"
        "facts: 1 storybook\n"
    )


def test_a_plain_path_is_the_same_as_the_root_option(fixtures: Path, capsys: pytest.CaptureFixture[str]) -> None:
    place = str(fixtures / "react-faults")
    plain = (facts.main([place]), capsys.readouterr().out)
    assert plain == (facts.main(["--root", place]), capsys.readouterr().out)
    assert plain[1].endswith("facts: 1 storybook\n")


def test_no_storybook_exits_one(write: Write, run: Run) -> None:
    write({"package.json": package({"react": "19.0.0"})})
    assert run() == (1, "facts: 0 storybooks\n")


def test_a_build_folder_and_node_modules_hold_no_storybook(write: Write, run: Run) -> None:
    write(
        {
            "node_modules/a/.storybook/main.ts": MAIN,
            "dist/.storybook/main.ts": MAIN,
            ".claude/worktrees/b/.storybook/main.ts": MAIN,
            "site/iframe.html": "",
            "site/index.json": "",
            "site/.storybook/main.ts": MAIN,
        }
    )
    assert run() == (1, "facts: 0 storybooks\n")


def test_a_root_that_is_not_a_folder_exits_two(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert facts.main(["--root", str(tmp_path / "gone")]) == 2
    assert capsys.readouterr().err == "facts: gone is not a folder\n"


@pytest.mark.parametrize(
    ("spec", "shown", "record"),
    [
        ("11.0.8", "11.0.8", "11.0.8, same version"),
        ("^11.0.0", "^11.0.0", "11.0.8, the declared version is a range, install the packages to compare"),
        ("10.4.2", "10.4.2", "11.0.8, installed is older, check the version column of each source"),
        ("latest", "latest", "11.0.8, the version of this Storybook is unknown"),
        ("catalog:", "11.0.8", "11.0.8, same version"),
        ("catalog:old", "10.1.0", "11.0.8, installed is older, check the version column of each source"),
        ("catalog:gone", "catalog:gone", "11.0.8, the version of this Storybook is unknown"),
    ],
)
def test_a_declared_version_is_not_an_installed_one(write: Write, run: Run, spec: str, shown: str, record: str) -> None:
    catalogs = (
        "packages:\n  - a\ncatalog:\n  react: 19.0.0\n  'storybook': 11.0.8\ncatalogs:\n  old:\n    storybook: 10.1.0\n"
    )
    write({"package.json": package({"storybook": spec}), "pnpm-workspace.yaml": catalogs})
    _, out = run()
    assert _line(out, "version") == f"{shown} (declared, not installed)"
    assert _line(out, "record") == record


@pytest.mark.parametrize(
    ("version", "record", "skills"),
    [
        ("11.0.8", "11.0.8, same version", "npx storybook skills <id>"),
        ("11.0.8-beta.1", "11.0.8, same version", "npx storybook skills <id>"),
        (
            "11.0.10",
            "11.0.8, installed is newer: read the live docs before you use a reference https://example.com/guide",
            "npx storybook skills <id>",
        ),
        (
            "9.1.20",
            "11.0.8, installed is older, check the version column of each source",
            "none, this Storybook is older than 11",
        ),
    ],
)
def test_the_installed_version_is_compared_as_numbers(
    site: Write, install: Install, run: Run, version: str, record: str, skills: str
) -> None:
    site({})
    install("", {"storybook": version})
    _, out = run()
    assert _line(out, "record") == record
    assert _line(out, "built-in skills") == skills


def test_a_missing_record_is_said_and_a_broken_record_exits_two(
    site: Write, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    site({"empty.toml": "[record]\n", "broken.toml": "[record"})
    root = ["--root", str(tmp_path), "--record"]
    assert facts.main([*root, str(tmp_path / "none.toml")]) == 0
    assert _line(capsys.readouterr().out, "record") == "no record file"
    assert facts.main([*root, str(tmp_path / "empty.toml")]) == 2
    assert facts.main([*root, str(tmp_path / "broken.toml")]) == 2


def test_a_linked_store_package_counts_as_installed(site: Write, install: Install, tmp_path: Path, run: Run) -> None:
    site({})
    install("node_modules/.pnpm/storybook@11.0.8", {"storybook": "11.0.8"})
    store = tmp_path / "node_modules/.pnpm/storybook@11.0.8/node_modules/storybook"
    os.symlink(store, tmp_path / "node_modules/storybook")
    _, out = run()
    assert _line(out, "version") == "11.0.8 (installed)"


def test_a_package_with_its_own_version_line_is_no_mismatch(site: Write, install: Install, run: Run) -> None:
    site({})
    install("", {**PACKAGES, "@storybook/icons": "2.1.0", "@storybook/addon-designs": "13.0.0"})
    code, out = run()
    assert (code, _line(out, "mismatch")) == (0, "none")


def test_a_root_package_for_another_storybook_is_no_mismatch(write: Write, install: Install, run: Run) -> None:
    write({"a/package.json": package({"storybook": "10.4.2"}), "a/.storybook/main.ts": MAIN})
    install("", {"storybook": "11.0.8", "@storybook/vue3-vite": "11.0.8"})
    install("a", {"storybook": "10.4.2", "@storybook/react-vite": "10.4.2"})
    code, out = run()
    assert (code, _line(out, "mismatch")) == (0, "none")


def test_the_root_package_that_only_serves_a_storybook_is_not_one(write: Write, run: Run) -> None:
    write({"package.json": package(PACKAGES), "ui/.storybook/main.ts": MAIN, "ui/package.json": "{}"})
    _, out = run()
    assert [row for row in out.splitlines() if row.startswith("storybook: ")] == ["storybook: ui"]


def test_a_config_folder_from_a_script_is_found(write: Write, run: Run) -> None:
    scripts = {"storybook": "storybook dev -c config/book"}
    write({"package.json": package(PACKAGES, scripts), "config/book/main.js": MAIN})
    _, out = run()
    assert _line(out, "storybook") == "."
    assert _line(out, "config") == "config/book"


def test_a_package_without_a_config_folder_is_still_listed(write: Write, run: Run) -> None:
    write({"package.json": package({"storybook": "11.0.8"})})
    code, out = run()
    assert code == 0
    assert [_line(out, key) for key in ("config", "framework", "addons", "read")] == ["none", "unknown", "none", "none"]


@pytest.mark.parametrize(
    ("text", "name"),
    [
        ("export default { framework: '@storybook/react-vite' }", "@storybook/react-vite"),
        (
            'export default { framework: { options: { name: "x" }, name: "@storybook/sveltekit" } }',
            "@storybook/sveltekit",
        ),
        ("export default { framework: getAbsolutePath('@storybook/vue3-vite') }", "@storybook/vue3-vite"),
        (
            "export default { framework: { name: dirname(resolve(join('@storybook/nextjs', 'package.json'))) } }",
            "@storybook/nextjs",
        ),
        (
            "// framework: '@storybook/old'\nexport default { framework: '@storybook/html-vite' }",
            "@storybook/html-vite",
        ),
        ("export default { framework }", None),
        ("export default { stories: [] }", None),
    ],
)
def test_the_framework_name_comes_from_each_form(text: str, name: str | None) -> None:
    assert framework(source("main.ts", text)) == name


@pytest.mark.parametrize(
    ("text", "names"),
    [
        ("addons: []", []),
        ("addons: ['a', \"b\"]", ["a", "b"]),
        ("addons: [{ name: 'a', options: { x: 'y' } }, getAbsolutePath('b')]", ["a", "b"]),
        ("addons: [\n 'a', // 'old'\n /* 'older', */ 'b' ]", ["a", "b"]),
        ("addons: [...shared, ...(CI ? ['@scope/addon'] : [])]", ["@scope/addon"]),
        ("addons: [import.meta.resolve('./local-preset.ts')]", ["./local-preset.ts"]),
    ],
)
def test_the_addon_names_come_from_each_form(text: str, names: list[str]) -> None:
    assert addons(source("main.ts", f"export default {{ {text} }}")) == names


def test_story_globs_take_text_and_folder_objects() -> None:
    main = source("main.ts", "export default { stories: ['../a/*.mdx', { directory: '../b', files: '*.x' }] }")
    assert story_globs(main) == ["../a/*.mdx", "../b"]


@pytest.mark.parametrize(
    ("name", "path"),
    [
        ("@storybook-astro/framework", "references/astro.md"),
        ("@storybook/sveltekit", "references/svelte.md"),
        ("@storybook/nextjs-vite", "references/react.md"),
        ("@storybook/tanstack-react", "references/react.md"),
        ("@storybook/preact-vite", "none"),
        ("@storybook/vue3-vite", "none"),
        (None, "none"),
    ],
)
def test_the_reference_follows_the_framework(name: str | None, path: str) -> None:
    assert facts.reference(name) == path


def test_project_rules_list_each_file_once(site: Write, tmp_path: Path, run: Run) -> None:
    site(
        {
            "AGENTS.md": "rules",
            ".storybook/AGENTS.md": "rules",
            "devkit.toml": '[storybook]\nrules = ["docs/book.md", "docs/gone.md", "AGENTS.md"]\n',
            "docs/book.md": "rules",
            ".claude/skills/our-cards/SKILL.md": SKILL.format("Write a Story for a card"),
            ".claude/skills/write-stories/SKILL.md": SKILL.format("Write a story"),
            ".claude/skills/git-log/SKILL.md": SKILL.format("Read the history"),
            ".agents/skills/ui/SKILL.md": SKILL.format("Storybook rules"),
        }
    )
    os.symlink(tmp_path / "AGENTS.md", tmp_path / "CLAUDE.md")
    _, out = run()
    assert _line(out, "project rules") == (
        "AGENTS.md, .storybook/AGENTS.md, docs/book.md, .claude/skills/our-cards/SKILL.md, .agents/skills/ui/SKILL.md"
    )


def test_a_broken_settings_file_exits_two(site: Write, run: Run) -> None:
    site({"devkit.toml": "[storybook"})
    assert run()[0] == 2


def test_the_module_runs_as_a_command_on_the_fixture(fixtures: Path) -> None:
    done = subprocess.run(
        [sys.executable, "-m", "devkit_storybook.facts", "--root", str(fixtures / "react-faults")],
        env={**os.environ, "PYTHONPATH": str(Path(facts.__file__).parents[1])},
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    assert _line(done.stdout, "version") == "11.0.8 (declared, not installed)"
    assert _line(done.stdout, "framework") == "@storybook/react-vite 11.0.8 (core, declared)"
    assert str(fixtures) not in done.stdout
