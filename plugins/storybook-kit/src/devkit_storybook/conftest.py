from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path

import pytest

FIXTURES = Path(__file__).resolve().parents[2] / "tests" / "fixtures"
MAIN = """export default {
  framework: '@storybook/react-vite',
  stories: ['../src/**/*.mdx', '../src/**/*.stories.tsx'],
  addons: ['@storybook/addon-a11y', '@storybook/addon-docs'],
};
"""
PREVIEW = "export default { tags: ['autodocs'], parameters: { a11y: { test: 'error' } } };\n"
PACKAGES = {
    "storybook": "11.0.8",
    "@storybook/react-vite": "11.0.8",
    "@storybook/addon-a11y": "11.0.8",
    "@storybook/addon-docs": "11.0.8",
}
Write = Callable[[dict[str, str]], Path]
Install = Callable[[str, dict[str, str]], None]


def package(packages: dict[str, str], scripts: dict[str, str] | None = None) -> str:
    return json.dumps({"scripts": scripts or {}, "devDependencies": packages}, indent=2)


@pytest.fixture
def write(tmp_path: Path) -> Write:
    def _write(files: dict[str, str]) -> Path:
        for name, text in files.items():
            path = tmp_path / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        return tmp_path

    return _write


@pytest.fixture
def site(write: Write) -> Write:
    base = {"package.json": package(PACKAGES), ".storybook/main.ts": MAIN, ".storybook/preview.ts": PREVIEW}
    return lambda files: write({**base, **files})


@pytest.fixture
def install(tmp_path: Path) -> Install:
    def _install(folder: str, packages: dict[str, str]) -> None:
        for name, version in packages.items():
            target = tmp_path / folder / "node_modules" / name
            target.mkdir(parents=True, exist_ok=True)
            (target / "package.json").write_text(json.dumps({"name": name, "version": version}), encoding="utf-8")

    return _install


@pytest.fixture
def fixtures() -> Path:
    return FIXTURES
