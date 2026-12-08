"""Evidence page for one slice: paths, counts, IDs and statuses, never source text.

Reads the changed files through `devkit_lints.changed_files`, test markers, the red-then-green record, the
acceptance rows of `python -m devkit_worklog.acceptance`, the reviewer verdict, the slice-override line and the
work log. Writes the `[evidence] page` file (default `out/evidence.md`). Keys: `[evidence] page, verdict,
red_green`; `[worklog] log`; `[slice] plan, ref_pattern`; `[lints] skip`.
Exit 0 when each changed code file has a changed test, 1 when one has none, 2 on a bad base or config.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import subprocess
import sys
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import devkit_config
from devkit_lints import red_green
from devkit_lints.changed_files import BaseError, ChangedFile, changed_files, merge_base
from devkit_lints.settings import EVIDENCE_DEFAULTS, WORKLOG_DEFAULTS, ConfigError, typed_table
from devkit_lints.slice_check import has_override, kind, load_budget, requirement_ids

EXIT_OK, EXIT_UNCOVERED, EXIT_ERROR = 0, 1, 2
DEFAULT_PAGE = Path(EVIDENCE_DEFAULTS["page"])
ACCEPTANCE_MODULE = "devkit_worklog"
CODE_SUFFIXES = {".py", ".js", ".ts"}
NONE_LINE = "- none"
VERIFY_UNAVAILABLE = "- verify is not available"
DECISIONS = {"approve", "block", "request-changes", "comment"}
TEST_NAME = re.compile(r"^test_|_test$|\.test$|\.spec$")
ID_CELL, TESTS_CELL, STATUS_CELL = 0, 2, 4

TraceReader = Callable[[str], str]


class TraceUnavailable(Exception):
    """The acceptance rows cannot be read: no work-log package, or its command failed."""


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


def run_acceptance(app: str, root: Path) -> str:
    if importlib.util.find_spec(ACCEPTANCE_MODULE) is None:
        raise TraceUnavailable(f"{ACCEPTANCE_MODULE} is not installed")
    command = [sys.executable, "-m", f"{ACCEPTANCE_MODULE}.acceptance", "--app", app]
    try:
        done = subprocess.run(command, cwd=root, capture_output=True, text=True, check=False)
    except OSError as exc:
        raise TraceUnavailable(str(exc)) from None
    if done.returncode != 0:
        raise TraceUnavailable(f"acceptance exited {done.returncode}")
    return done.stdout


def table_cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def is_data_row(line: str) -> bool:
    if not line.lstrip().startswith("|"):
        return False
    first = table_cells(line)[ID_CELL]
    return bool(first) and first != "ID" and not set(first) <= set("-: ")


def verify_section(app: str, ids: list[str], trace: TraceReader) -> list[str]:
    try:
        report = trace(app)
    except TraceUnavailable:
        return [VERIFY_UNAVAILABLE]
    rows = [table_cells(ln) for ln in report.splitlines() if is_data_row(ln)]
    rows = [c for c in rows if len(c) > STATUS_CELL]
    return bullets([f"{c[ID_CELL]}: tests {c[TESTS_CELL]}, {c[STATUS_CELL]}" for c in rows if c[ID_CELL] in ids])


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


def work_log_section(root: Path, ids: list[str]) -> list[str]:
    path = root / typed_table(root, "worklog", WORKLOG_DEFAULTS)["log"]
    if not path.is_file():
        return [NONE_LINE]
    refs: Counter[str] = Counter()
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict) and row.get("ref") in ids:
            refs[str(row["ref"])] += 1
    return bullets([f"{ref}: {n} rows" for ref, n in sorted(refs.items())])


def section(title: str, lines: list[str]) -> list[str]:
    return [f"## {title}", "", *lines, ""]


def build(root: Path, base: str, app: str, trace: TraceReader) -> Page:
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
    lines += section("Verify rows", verify_section(app, ids, trace))
    lines += section("Reviewer verdict", verdict_section(root))
    lines += section("Slice override", override_section(root))
    lines += section("Work log rows", work_log_section(root, ids))
    lines += section("Code files without a changed test", bullets(missing) if missing else [NONE_LINE])
    return Page(base, files, ids_by_test, missing, "\n".join(lines))


def default_app(root: Path) -> str:
    found = devkit_config.apps(root)
    return found[0] if found else ""


def main(argv: list[str] | None = None, trace: TraceReader | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="HEAD")
    parser.add_argument("--app", default=None)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    root: Path = args.root
    try:
        app = args.app if args.app is not None else default_app(root)
        reader = trace or (lambda name: run_acceptance(name, root))
        page = build(root, args.base, app, reader)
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
