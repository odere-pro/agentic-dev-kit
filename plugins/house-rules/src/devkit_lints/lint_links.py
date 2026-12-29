from __future__ import annotations

import argparse
import importlib.util
import re
import shlex
import sys
import tomllib
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

from devkit_lints import resolve_root
from devkit_lints.lint_style import md_files
from devkit_lints.settings import ConfigError, typed_table

CHECKS = ("links", "fences", "commands", "paths")
SHELL_TAGS = frozenset({"", "bash", "sh", "shell", "console", "zsh"})
PYTHONS = frozenset({"python", "python3"})
FLAGS_WITH_VALUE = frozenset({"--extra", "--with", "--python", "-p", "--group", "--project", "--package"})
FENCE_OPEN = re.compile(r"^\s*(`{3,}|~{3,})\s*([^`\s]*)")
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
CODE_SPAN = re.compile(r"`([^`\n]+)`")
PATH_SPAN = re.compile(r"^[\w./*-]+/[\w./*-]+$")
SCHEME = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")
SEGMENT_SPLIT = re.compile(r"&&|\|\||;|\|")
TARGET = re.compile(r"^([^\s#.=:\t][^:=#]*?)\s*:(?!=)", re.MULTILINE)
PLACEHOLDER = re.compile(r"<[^\s<>](?:[^<>]*[^\s<>])?>")
BLANK = "<>"
STAR_RUN = re.compile(r"\*{2,}")
LINE_SUFFIX = re.compile(r":\d+(?:-\d+)?$")


@dataclass
class Doc:
    prose: list[tuple[int, str]] = field(default_factory=list)
    blocks: list[tuple[str, list[tuple[int, str]]]] = field(default_factory=list)
    unclosed: int = 0


def split_doc(lines: list[str]) -> Doc:
    doc = Doc()
    fence, tag, start = "", "", 0
    body: list[tuple[int, str]] = []
    for no, raw in enumerate(lines, 1):
        if not fence:
            if match := FENCE_OPEN.match(raw):
                fence, tag, start, body = match.group(1), match.group(2).lower(), no, []
            else:
                doc.prose.append((no, raw))
            continue
        stripped = raw.strip()
        if stripped and stripped == fence[0] * len(stripped) and len(stripped) >= len(fence):
            doc.blocks.append((tag, body))
            fence = ""
        else:
            body.append((no, raw))
    if fence:
        doc.unclosed = start
        doc.blocks.append((tag, body))
    return doc


@dataclass(frozen=True)
class Repo:
    root: Path

    def make_targets(self) -> set[str]:
        makefile = self.root / "Makefile"
        text = makefile.read_text(encoding="utf-8") if makefile.is_file() else ""
        return {name for m in TARGET.finditer(text) for name in m.group(1).split()}

    def extras(self) -> set[str] | None:
        path = self.root / "pyproject.toml"
        if not path.is_file():
            return None
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        return set(data.get("project", {}).get("optional-dependencies", {}))


def check_links(repo: Repo, path: Path, doc: Doc) -> Iterator[tuple[int, str]]:
    for no, raw in doc.prose:
        for target in LINK.findall(CODE_SPAN.sub("", raw)):
            file_part = target.split("#", 1)[0].split("?", 1)[0]
            if not file_part or SCHEME.match(target):
                continue
            base = repo.root if file_part.startswith("/") else path.parent
            if not (base / file_part.lstrip("/")).exists():
                yield no, f"D1 broken link '{target}'"


def _module(name: str) -> bool:
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):
        return False


def check_python(repo: Repo, args: list[str]) -> list[str]:
    if args[:1] == ["-m"] and len(args) > 1:
        return [] if BLANK in args[1] or _module(args[1]) else [f"module '{args[1]}' not found"]
    script = next((a for a in args if a.endswith(".py") or BLANK in a), BLANK)
    return [] if BLANK in script or (repo.root / script).exists() else [f"script '{script}' not found"]


def check_uv(repo: Repo, args: list[str]) -> list[str]:
    if args[:1] == ["sync"]:
        extras = repo.extras()
        wanted = [args[i + 1] for i, a in enumerate(args[:-1]) if a == "--extra" and BLANK not in args[i + 1]]
        return [f"extra '{x}' is not in pyproject.toml" for x in wanted if extras is not None and x not in extras]
    rest = _drop_flags(args[1:]) if args[:1] == ["run"] else []
    return check_python(repo, rest[1:]) if rest[:1] and rest[0] in PYTHONS else []


def _drop_flags(tokens: list[str]) -> list[str]:
    rest = list(tokens)
    while rest and rest[0].startswith("-"):
        if rest.pop(0) in FLAGS_WITH_VALUE and rest:
            rest.pop(0)
    return rest


def check_segment(repo: Repo, segment: str) -> list[str]:
    try:
        tokens = shlex.split(segment)
    except ValueError:
        tokens = segment.split()
    head, args = (tokens[0], tokens[1:]) if tokens else ("", [])
    if head == "make":
        targets = repo.make_targets()
        names = [a for a in args if not a.startswith("-") and "=" not in a and BLANK not in a]
        return [f"make target '{n}' not in Makefile" for n in names if n not in targets]
    if head == "uv":
        return check_uv(repo, args)
    return check_python(repo, args) if head in PYTHONS else []


def check_commands(repo: Repo, path: Path, doc: Doc) -> Iterator[tuple[int, str]]:
    for tag, body in doc.blocks:
        if tag not in SHELL_TAGS:
            continue
        for no, raw in body:
            text = re.sub(r"\s+#.*$", "", raw.strip().removeprefix("$ "))
            if not text or text.startswith("#"):
                continue
            for segment in SEGMENT_SPLIT.split(PLACEHOLDER.sub(BLANK, text)):
                for message in check_segment(repo, segment.strip()):
                    yield no, f"D3 {message}"


def path_exists(root: Path, candidate: str) -> bool:
    if "*" not in candidate:
        return (root / candidate).exists()
    parts = (part if part == "**" else STAR_RUN.sub("*", part) for part in candidate.split("/"))
    return any(root.glob("/".join(parts)))


def anchor(root: Path, path: Path, candidate: str) -> tuple[Path, str]:
    if not candidate.startswith("../"):
        return root, candidate
    base, rest = path.parent, candidate
    while rest.startswith("../"):
        base, rest = base.parent, rest.removeprefix("../").lstrip("/")
    return base, rest


def check_paths(repo: Repo, path: Path, doc: Doc) -> Iterator[tuple[int, str]]:
    for no, raw in doc.prose:
        for span in CODE_SPAN.findall(raw):
            candidate = LINE_SUFFIX.sub("", span.strip().split("::", 1)[0])
            if not PATH_SPAN.match(candidate) or SCHEME.match(candidate) or candidate.startswith("/"):
                continue
            base, rest = anchor(repo.root, path, candidate)
            if not base.is_relative_to(repo.root) or not (base / rest.split("/", 1)[0]).is_dir():
                continue
            if not path_exists(base, rest):
                yield no, f"D4 path '{candidate}' does not exist"


def check_file(root: Path, path: Path, checks: frozenset[str]) -> list[str]:
    repo = Repo(root)
    doc = split_doc(path.read_text(encoding="utf-8").splitlines())
    found: list[tuple[int, str]] = []
    if "links" in checks:
        found += check_links(repo, path, doc)
    if "fences" in checks and doc.unclosed:
        found.append((doc.unclosed, "D2 code fence opened here is never closed"))
    if "commands" in checks:
        found += check_commands(repo, path, doc)
    if "paths" in checks:
        found += check_paths(repo, path, doc)
    rel = path.relative_to(root)
    return [f"{rel}:{no}: {message}" for no, message in found]


def settings(root: Path) -> frozenset[str]:
    chosen = typed_table(root, "lints", {"link_checks": list(CHECKS)})["link_checks"]
    if not set(chosen) <= set(CHECKS):
        raise ConfigError(f"devkit.toml [lints] link_checks must be a list from {', '.join(CHECKS)}")
    return frozenset(chosen)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Docs point at real things.")
    ap.add_argument("--root", type=Path, default=None)
    args = ap.parse_args(argv)
    root = resolve_root(args.root)
    try:
        checks = settings(root)
    except ConfigError as exc:
        print(f"lint-links: {exc}", file=sys.stderr)
        return 2
    files = md_files(root)
    problems = [line for path in files for line in check_file(root, path, checks)]
    for line in problems:
        print(line)
    print(f"lint-links: {len(problems)} problems in {len(files)} files")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
