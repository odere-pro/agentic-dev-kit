from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from devkit_storybook import audit
from devkit_storybook.conftest import MAIN, PACKAGES, PREVIEW, Write, package

pytestmark = pytest.mark.req("SK-05")

BUDGET_SECONDS = 10


def _run(root: Path, capsys: pytest.CaptureFixture[str], *args: str) -> tuple[int, list[str]]:
    code = audit.main(["--root", str(root), *args])
    return code, capsys.readouterr().out.splitlines()


def test_the_fault_fixture_gives_each_level_and_open_items(fixtures: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, lines = _run(fixtures / "react-faults", capsys)
    assert code == 1
    assert [" ".join(row.split()[:3]) for row in lines if not row.startswith(("guide", "audit"))] == [
        "HIGH UP-11 src/Button.stories.tsx:7",
        "HIGH UP-17 package.json:6",
        "MEDIUM QA-01 src/Card.tsx:1",
        "MEDIUM QA-03 src/Button.stories.tsx:19",
        "LOW QA-06 src/Button.stories.tsx:20",
    ]
    assert "guide: done interaction tests" in lines
    assert "guide: open accessibility tests: the addon is there, set a11y: { test: 'error' } in the preview" in lines
    assert lines[-1] == "audit: 2 high, 2 medium, 1 low, 5 guide items open"


def test_the_clean_fixture_gives_no_finding(fixtures: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, lines = _run(fixtures / "astro-clean", capsys)
    assert code == 0
    assert all(row.startswith("guide: done ") for row in lines[:-1])
    assert lines[-1] == "audit: 0 high, 0 medium, 0 low, 0 guide items open"


def test_only_upgrade_leaves_out_the_quality_rules_and_the_guide(
    fixtures: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, lines = _run(fixtures / "react-faults", capsys, "--only", "upgrade")
    assert code == 1
    assert [row.split()[1] for row in lines[:-1]] == ["UP-11", "UP-17"]
    assert lines[-1] == "audit: 2 high, 0 medium, 0 low, guide not checked"


def test_only_quality_leaves_out_the_upgrade_rules(fixtures: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, lines = _run(fixtures / "react-faults", capsys, "--only", "quality")
    assert code == 1
    assert not any(" UP-" in row for row in lines)
    assert lines[-1] == "audit: 0 high, 2 medium, 1 low, 5 guide items open"


def test_a_low_finding_alone_passes(site: Write, capsys: pytest.CaptureFixture[str]) -> None:
    root = site({"src/a.stories.tsx": "export const Map = {};"})
    code, lines = _run(root, capsys)
    assert code == 0
    assert lines[-1].startswith("audit: 0 high, 0 medium, 1 low, ")


@pytest.mark.parametrize(
    ("files", "item"),
    [
        ({"src/a.stories.tsx": "export const A = { play: async () => {} };"}, "interaction tests"),
        ({}, "accessibility tests"),
        ({"src/a.test.ts": "await expect(x).toMatchScreenshot();"}, "visual tests"),
        ({"visual/setup.ts": "await expect(page).toMatchScreenshot(name);"}, "visual tests"),
        ({"package.json": package({**PACKAGES, "@chromatic-com/storybook": "5.5.0"})}, "visual tests"),
        ({".github/workflows/ci.yml": "steps:\n  - run: npx vitest --project=storybook\n"}, "tests in CI"),
        ({"Makefile": "test:\n\tnpx storybook tools test run\n"}, "tests in CI"),
        ({"package.json": package(PACKAGES, {"test": "vitest run"})}, "tests in CI"),
        ({}, "docs addon"),
        ({}, "automatic docs"),
        ({"src/Intro.mdx": "# Intro"}, "MDX pages"),
    ],
)
def test_a_guide_item_is_done(
    site: Write, capsys: pytest.CaptureFixture[str], files: dict[str, str], item: str
) -> None:
    _, lines = _run(site(files), capsys)
    assert f"guide: done {item}" in lines


@pytest.mark.parametrize(
    ("files", "item"),
    [
        ({"src/a.stories.tsx": "export const A = { args: { text: 'play: now' } };"}, "interaction tests"),
        ({".storybook/main.ts": MAIN.replace("'@storybook/addon-a11y', ", "")}, "accessibility tests"),
        ({".storybook/preview.ts": PREVIEW.replace("'error'", "'todo'")}, "accessibility tests"),
        ({"src/a.test.ts": "// toMatchScreenshot()"}, "visual tests"),
        ({".github/workflows/ci.yml": "steps:\n  # - run: vitest\n  - run: tsc\n"}, "tests in CI"),
        ({"package.json": package({**PACKAGES, "vitest": "5.1.2"})}, "tests in CI"),
        ({".storybook/main.ts": MAIN.replace("addon-docs", "addon-themes")}, "docs addon"),
        ({".storybook/preview.ts": PREVIEW.replace("'autodocs'", "'!autodocs'")}, "automatic docs"),
        ({"docs/Intro.mdx": "# Intro"}, "MDX pages"),
    ],
)
def test_a_guide_item_is_open(
    site: Write, capsys: pytest.CaptureFixture[str], files: dict[str, str], item: str
) -> None:
    _, lines = _run(site(files), capsys)
    assert [row for row in lines if row.startswith(f"guide: open {item}: ")]


def test_two_storybooks_name_the_place_and_keep_their_own_files(
    site: Write, capsys: pytest.CaptureFixture[str]
) -> None:
    root = site(
        {
            "ui/.storybook/main.ts": MAIN,
            "ui/package.json": package(PACKAGES),
            "ui/src/a.stories.tsx": "export const n = 3;",
        }
    )
    _, lines = _run(root, capsys)
    assert [row.split()[2] for row in lines if " QA-08 " in row] == ["ui/src/a.stories.tsx:1"]
    assert "guide: done docs addon in ." in lines
    assert "guide: done docs addon in ui" in lines


def test_a_story_outside_the_package_folder_is_read_through_the_globs(
    write: Write, capsys: pytest.CaptureFixture[str]
) -> None:
    main = MAIN.replace("../src/**/*.stories.tsx", "../../../packages/*/src/*.stories.tsx")
    root = write(
        {
            "apps/book/.storybook/main.ts": main,
            "apps/book/package.json": package(PACKAGES),
            "packages/ui/src/a.stories.tsx": "export const n = 3;",
        }
    )
    _, lines = _run(root, capsys)
    assert [row.split()[2] for row in lines if " QA-08 " in row] == ["packages/ui/src/a.stories.tsx:1"]


def test_no_storybook_exits_one_and_a_bad_root_exits_two(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _run(tmp_path, capsys) == (1, ["audit: 0 storybooks"])
    assert audit.main(["--root", str(tmp_path / "gone")]) == 2


def test_the_output_is_the_same_at_each_run_and_holds_no_absolute_path(
    fixtures: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    first = _run(fixtures, capsys)
    assert first == _run(fixtures, capsys)
    assert str(fixtures) not in "\n".join(first[1])


@pytest.mark.parametrize(
    "row",
    [
        "export const a: Array<string",
        "import { a, b, c",
        "/* open",
        "it's {{{ ((( [[[",
        "   \t   ",
        "storybook storybook a11y: { test: ",
        "const s = `",
        "setConfig({ globalTypes: { ",
    ],
)
def test_a_file_with_5000_lines_does_not_stop_the_audit(
    site: Write, capsys: pytest.CaptureFixture[str], row: str
) -> None:
    text = "\n".join([row] * 5000)
    root = site({"src/a.stories.tsx": text, "src/B.tsx": text, ".storybook/preview.ts": text})
    start = time.process_time()
    _, lines = _run(root, capsys)
    assert time.process_time() - start < BUDGET_SECONDS
    assert lines[-1].startswith("audit: ")


def test_the_module_runs_as_a_command(fixtures: Path) -> None:
    done = subprocess.run(
        [sys.executable, "-m", "devkit_storybook.audit", "--root", str(fixtures / "astro-clean")],
        env={**os.environ, "PYTHONPATH": str(Path(audit.__file__).parents[1])},
        capture_output=True,
        text=True,
        check=False,
    )
    assert (done.returncode, done.stderr) == (0, "")
