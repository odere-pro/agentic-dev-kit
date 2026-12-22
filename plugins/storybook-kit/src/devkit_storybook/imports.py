from __future__ import annotations

import os
import re
from collections import defaultdict
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

from devkit_storybook.files import normal
from devkit_storybook.jstext import Source
from devkit_storybook.project import Project

STATEMENT = re.compile(r"""\b(?:import|export)\b([^;"'`]{0,2000}?)\bfrom\s*["']([^"'\n]+)["']""")
DYNAMIC = re.compile(r"""\bimport\(\s*["']([^"'\n]+)["']""")
WORD = re.compile(r"[\w$]+|\*")
EXPORTED = re.compile(r"\bexport\s+(?:default\s+)?(?:async\s+)?(?:const|let|var|function|class)\s+(\w+)")
SUFFIXES = (".tsx", ".ts", ".jsx", ".js", ".mjs", ".mts", ".vue", ".svelte", ".astro")
COMPILED = re.compile(r"\.[cm]?jsx?$")
ANY = frozenset({"*"})
DEPTH = 4


@dataclass(frozen=True)
class Import:
    names: frozenset[str]
    spec: str


def imports(src: Source) -> list[Import]:
    found = [Import(frozenset(WORD.findall(m.group(1))), m.group(2)) for m in STATEMENT.finditer(src.code)]
    return found + [Import(ANY, spec) for spec in DYNAMIC.findall(src.code)]


def package_name(spec: str) -> str:
    parts = spec.split("/")
    return "/".join(parts[:2]) if spec.startswith("@") else parts[0]


def exported(path: Path, src: Source) -> frozenset[str]:
    own = path.parent.name if path.stem == "index" else path.stem
    return frozenset({own, *EXPORTED.findall(src.mask)})


class Resolver:
    def __init__(self, project: Project) -> None:
        self.project = project
        self.sources = project.sources

    @cached_property
    def by_name(self) -> dict[str, list[Path]]:
        out: dict[str, list[Path]] = defaultdict(list)
        for path in self.sources:
            for key in {path.name, path.stem, *([path.parent.name] if path.stem == "index" else [])}:
                out[key].append(path)
        return out

    def _file(self, base: Path) -> Path | None:
        bare = Path(COMPILED.sub("", str(base)))
        tries = [base, *(Path(f"{base}{s}") for s in SUFFIXES), *(base / f"index{s}" for s in SUFFIXES)]
        tries += [Path(f"{bare}{s}") for s in SUFFIXES]
        return next((p for p in tries if p in self.sources), None)

    def _alias(self, spec: str) -> list[Path]:
        tail = spec.partition("/")[2]
        if not tail or package_name(spec) in self.project.declared:
            return []
        end = os.sep + tail
        ends = {end, f"{end}{os.sep}index"}
        return [
            path
            for path in self.by_name.get(tail.rsplit("/", 1)[-1], [])
            if str(path).endswith(end) or any(str(path.with_suffix("")).endswith(e) for e in ends)
        ]

    def resolve(self, origin: Path, spec: str) -> list[Path]:
        if spec.startswith("."):
            found = self._file(normal(origin.parent / spec))
            return [found] if found else []
        return self._alias(spec)

    def reached(self, origin: Path, names: frozenset[str] | None = None, depth: int = 0) -> set[Path]:
        out: set[Path] = set()
        if depth > DEPTH or origin not in self.sources:
            return out
        for item in imports(self.sources[origin]):
            if names is not None and not self._passes(names, item.names):
                continue
            wanted = item.names if names is None or "*" not in item.names else names
            for path in self.resolve(origin, item.spec):
                if names is None or "*" not in item.names or names & (ANY | exported(path, self.sources[path])):
                    out.add(path)
                if path.stem == "index":
                    out |= self.reached(path, wanted, depth + 1)
        return out

    @staticmethod
    def _passes(names: frozenset[str], offered: frozenset[str]) -> bool:
        return bool(names & offered) or "*" in names | offered
