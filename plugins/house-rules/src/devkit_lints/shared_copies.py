from __future__ import annotations

import argparse
import ast
import sys
from dataclasses import dataclass
from pathlib import Path

from devkit_lints import resolve_root
from devkit_lints.import_graph import imports, modules

SOURCE_PLUGIN = "pii-guard"
SHARED = ("devkit_config", "devkit_privacy")
IGNORED = frozenset({"__pycache__"})


@dataclass(frozen=True)
class Finding:
    rel: str
    code: str
    detail: str

    def text(self) -> str:
        return f"{self.rel}: {self.code} {self.detail}"


def _tree(folder: Path) -> dict[str, bytes]:
    return {
        path.relative_to(folder).as_posix(): path.read_bytes()
        for path in sorted(folder.rglob("*"))
        if path.is_file() and not IGNORED & set(path.relative_to(folder).parts)
    }


def _compare(root: Path, source: dict[str, bytes], copy: Path) -> list[Finding]:
    rel = copy.relative_to(root).as_posix()
    held = _tree(copy)
    return [
        *(Finding(f"{rel}/{name}", "SC-01", "missing from the copy") for name in sorted(source.keys() - held.keys())),
        *(
            Finding(f"{rel}/{name}", "SC-02", "differs from the source")
            for name in sorted(source.keys() & held.keys())
            if source[name] != held[name]
        ),
        *(Finding(f"{rel}/{name}", "SC-03", "not in the source") for name in sorted(held.keys() - source.keys())),
    ]


def _copy_findings(root: Path, package: str) -> list[Finding]:
    plugins = root / "plugins"
    source = plugins / SOURCE_PLUGIN / "src" / package
    if not source.is_dir():
        return [Finding(source.relative_to(root).as_posix(), "SC-01", "the source folder is missing")]
    tree = _tree(source)
    copies = sorted(p for p in plugins.glob(f"*/src/{package}") if p != source)
    return [f for copy in copies for f in _compare(root, tree, copy)]


def _needs_copy(root: Path) -> list[Finding]:
    found: list[Finding] = []
    for mod in modules(root):
        if mod.plugin == SOURCE_PLUGIN or mod.name.split(".")[0] in SHARED:
            continue
        tree = ast.parse(mod.path.read_text(encoding="utf-8"))
        wanted = {i.name.split(".")[0] for i in imports(tree)} & set(SHARED)
        found += [
            Finding(mod.rel, "SC-04", f"imports {package}, but plugins/{mod.plugin}/src has no copy")
            for package in sorted(wanted)
            if not (root / "plugins" / mod.plugin / "src" / package).is_dir()
        ]
    return found


def scan(root: Path) -> list[Finding]:
    found = [f for package in SHARED for f in _copy_findings(root, package)]
    return sorted({*found, *_needs_copy(root)}, key=lambda f: (f.rel, f.code))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Each plugin keeps a byte-equal copy of the shared packages, so it runs from its own folder alone."
    )
    ap.add_argument("--root", type=Path, default=None)
    args = ap.parse_args(argv)
    found = scan(resolve_root(args.root))
    for item in found:
        print(item.text())
    print(f"lint-shared: {len(found)} problems in {len(SHARED)} shared packages")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
