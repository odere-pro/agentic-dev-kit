from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import devkit_config
from devkit_lints import red_green_record as red_green
from devkit_lints.changed_files import BaseError, ChangedFile, changed_files, merge_base
from devkit_lints.settings import EVIDENCE_DEFAULTS, ConfigError, typed_table
from devkit_lints.slice_check import has_override, kind, load_budget, requirement_ids

EXIT_OK, EXIT_UNCOVERED, EXIT_ERROR = 0, 1, 2
DEFAULT_PAGE = Path(EVIDENCE_DEFAULTS["page"])
CODE_SUFFIXES = {".py", ".js", ".ts"}
NONE_LINE = "- none"
DECISIONS = {"approve", "block", "request-changes", "comment"}
TEST_NAME = re.compile(r"^test_|_test$|\.test$|\.spec$")


@dataclass(frozen=True)
class Page:
    base: str
    files: list[tuple[ChangedFile, str]]
    ids_by_test: dict[str, list[str]]
    uncovered: list[str]
    text: str


def stem(path: str) -> str:
    return TEST_NAME.sub("", Path(path).stem)


def needs_test(path: str, file_kind: str) -> bool:
    name = Path(path)
    return file_kind == "production" and name.suffix in CODE_SUFFIXES and name.name != "__init__.py"


def skip_names(root: Path) -> frozenset[str]:
    names = devkit_config.table(root, "lints", {"skip": []})["skip"]
    return frozenset(n for n in names if isinstance(n, str))


def is_skipped(path: str, skipped: frozenset[str]) -> bool:
    return bool(skipped & set(Path(path).parts[:-1]))


def mentions(text: str, name: str) -> bool:
    return re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", text) is not None


def read_text(root: Path, path: str) -> str:
    try:
        return (root / path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def import_lines(text: str) -> str:
    return "\n".join(ln for ln in text.splitlines() if re.match(r"\s*(import|from)\b|.*\brequire\(", ln))


def uncovered_files(
    files: list[tuple[ChangedFile, str]], root: Path | None = None, skipped: frozenset[str] = frozenset()
) -> list[str]:
    tests = [f.path for f, k in files if k == "test"]
    test_stems = {stem(t) for t in tests}
    texts = [read_text(root, t) for t in tests] if root else []
    wanted = [f.path for f, k in files if needs_test(f.path, k) and not is_skipped(f.path, skipped)]
    covered = {p for p in wanted if Path(p).stem in test_stems or any(mentions(t, Path(p).stem) for t in texts)}
    grew = True
    while grew and root:
        grew = False
        reached = [import_lines(read_text(root, p)) for p in covered]
        for p in wanted:
            if p not in covered and any(mentions(r, Path(p).stem) for r in reached):
                covered.add(p)
                grew = True
    return [p for p in wanted if p not in covered]


def bullets(items: list[str]) -> list[str]:
    return [f"- {item}" for item in items] or [NONE_LINE]


def files_section(files: list[tuple[ChangedFile, str]]) -> list[str]:
    return bullets([f"{k} {f.added} lines {'new ' if f.untracked else ''}{f.path}" for f, k in files])


def tests_section(ids_by_test: dict[str, list[str]]) -> list[str]:
    return bullets([f"{path}: {', '.join(ids) or 'no requirement id'}" for path, ids in sorted(ids_by_test.items())])


def red_green_section(root: Path, ids: list[str]) -> list[str]:
    records = [r for r in red_green.load(red_green.record_path(root)).values() if r.req in ids]
    counts = Counter((r.req, red_green.reading(r)) for r in records)
    return bullets([f"{req}: {reading} {n}" for (req, reading), n in sorted(counts.items())])


def verdict_section(root: Path) -> list[str]:
    path = root / typed_table(root, "evidence", EVIDENCE_DEFAULTS)["verdict"]
    if not path.is_file():
        return [NONE_LINE]
    try:
        verdict = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return ["- verdict file is not valid JSON"]
    decision = verdict.get("decision") if isinstance(verdict, dict) else None
    explain = verdict.get("explain") if isinstance(verdict, dict) else None
    questions = [q for q in explain if isinstance(q, str)] if isinstance(explain, list) else []
    lines = [f"- decision: {decision if decision in DECISIONS else 'unknown'}", f"- questions: {len(questions)}"]
    return lines + [f"- question {i}: {' '.join(q.split())}" for i, q in enumerate(questions, 1)]


def override_section(root: Path) -> list[str]:
    return ["- slice-override: present"] if has_override(root, load_budget(root).plan) else [NONE_LINE]


def section(title: str, lines: list[str]) -> list[str]:
    return [f"## {title}", "", *lines, ""]


def build(root: Path, base: str) -> Page:
    budget = load_budget(root)
    files = [(f, kind(f.path)) for f in changed_files(root, base)]
    point = merge_base(root, base)
    ids_by_test = {f.path: requirement_ids(root, point, [f], budget.ref_pattern) for f, k in files if k == "test"}
    ids = sorted({i for found in ids_by_test.values() for i in found})
    missing = uncovered_files(files, root, skip_names(root))
    lines = [f"# Evidence for base {base}", ""]
    lines += section("Changed files", files_section(files))
    lines += section("Tests and requirement IDs", tests_section(ids_by_test))
    lines += section("Red then green", red_green_section(root, ids))
    lines += section("Reviewer verdict", verdict_section(root))
    lines += section("Slice override", override_section(root))
    lines += section("Code files without a changed test", bullets(missing) if missing else [NONE_LINE])
    return Page(base, files, ids_by_test, missing, "\n".join(lines))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Evidence page for one slice: paths, counts, IDs and statuses, never source text."
    )
    parser.add_argument("--base", default="HEAD")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    root: Path = args.root
    try:
        page = build(root, args.base)
        target_name = typed_table(root, "evidence", EVIDENCE_DEFAULTS)["page"]
    except (BaseError, ConfigError, ValueError) as exc:
        print(f"evidence: {exc}", file=sys.stderr)
        return EXIT_ERROR
    target = root / target_name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(page.text, encoding="utf-8")
    print(f"evidence: wrote {target_name} files={len(page.files)} uncovered={len(page.uncovered)}")
    return EXIT_UNCOVERED if page.uncovered else EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
