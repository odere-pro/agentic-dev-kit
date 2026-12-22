from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from devkit_storybook.files import read, upward

TABLES = ("dependencies", "devDependencies", "optionalDependencies")
EXACT = re.compile(r"[v=]?\d+\.\d+\.\d+(?:[-+][\w.+-]+)?")
NUMBERS = re.compile(r"\d+(?:\.\d+)*")
ENTRY = r"^\s+[\"']?{name}[\"']?\s*:\s*[\"']?([^\"'\s#]+)"
OWN_VERSION = frozenset(
    {
        "@storybook/addon-coverage",
        "@storybook/addon-designs",
        "@storybook/addon-react-native-web",
        "@storybook/addon-styling-webpack",
        "@storybook/addon-svelte-csf",
        "@storybook/addon-webpack5-compiler-babel",
        "@storybook/addon-webpack5-compiler-swc",
        "@storybook/csf",
        "@storybook/eslint-config-storybook",
        "@storybook/global",
        "@storybook/icons",
        "@storybook/test-runner",
    }
)


@dataclass(frozen=True)
class Version:
    text: str
    installed: bool

    @property
    def exact(self) -> bool:
        return self.installed or EXACT.fullmatch(self.text) is not None

    @property
    def numbers(self) -> tuple[int, ...]:
        return numbers(self.text)


def numbers(text: str) -> tuple[int, ...]:
    found = NUMBERS.search(text)
    return tuple(int(part) for part in found.group().split(".")) if found else ()


def package_json(folder: Path) -> dict[str, Any]:
    try:
        data = json.loads(read(folder / "package.json") or "{}")
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def dependencies(folder: Path) -> dict[str, str]:
    data = package_json(folder)
    tables = [data.get(name) for name in TABLES]
    return {str(k): str(v) for table in tables if isinstance(table, dict) for k, v in table.items()}


def scripts(folder: Path) -> dict[str, str]:
    table = package_json(folder).get("scripts")
    return {str(k): str(v) for k, v in table.items()} if isinstance(table, dict) else {}


def declared_names(start: Path, root: Path) -> set[str]:
    return {name for folder in upward(start, root) for name in dependencies(folder)}


def _yaml_block(text: str, key: str) -> str:
    lines = text.splitlines()
    head = re.compile(rf"^[\"']?{re.escape(key)}[\"']?\s*:\s*(?:#.*)?$")
    for index, line in enumerate(lines):
        if head.match(line):
            body = []
            for row in lines[index + 1 :]:
                if row.strip() and not row.startswith((" ", "\t")):
                    break
                body.append(row)
            return "\n".join(body)
    return ""


def _dedent(text: str) -> str:
    rows = [row for row in text.splitlines() if row.strip()]
    width = min((len(row) - len(row.lstrip()) for row in rows), default=0)
    return "\n".join(row[width:] for row in rows)


def catalog_version(text: str, catalog: str, name: str) -> str | None:
    block = _yaml_block(text, "catalog")
    if catalog and catalog != "default":
        block = _yaml_block(_dedent(_yaml_block(text, "catalogs")), catalog)
    found = re.search(ENTRY.format(name=re.escape(name)), block, re.MULTILINE)
    return found.group(1) if found else None


def _resolve(spec: str, name: str, start: Path, root: Path) -> str:
    if not spec.startswith("catalog:"):
        return spec
    for folder in upward(start, root):
        found = catalog_version(read(folder / "pnpm-workspace.yaml"), spec.removeprefix("catalog:"), name)
        if found:
            return found
    return spec


def installed(name: str, start: Path, root: Path) -> tuple[str, Path] | None:
    for folder in upward(start, root):
        value = package_json(folder / "node_modules" / name).get("version")
        if value:
            return str(value), folder
    return None


def version(name: str, start: Path, root: Path) -> Version | None:
    found = installed(name, start, root)
    if found:
        return Version(found[0], True)
    for folder in upward(start, root):
        spec = dependencies(folder).get(name)
        if spec:
            return Version(_resolve(spec, name, start, root), False)
    return None


def _scoped(folder: Path) -> set[str]:
    scope = folder / "node_modules" / "@storybook"
    return {f"@storybook/{p.name}" for p in scope.iterdir()} if scope.is_dir() else set()


def mismatches(start: Path, root: Path) -> list[str]:
    core = installed("storybook", start, root)
    if core is None:
        return []
    names = {n for n in declared_names(start, root) if n.startswith("@storybook/")}
    for folder in upward(start, core[1]):
        names |= _scoped(folder)
    found = {name: installed(name, start, root) for name in names - OWN_VERSION}
    return [f"{name} {hit[0]}" for name, hit in sorted(found.items()) if hit and hit[0] != core[0]]
