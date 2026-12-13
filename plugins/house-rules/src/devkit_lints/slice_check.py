from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import devkit_config
from devkit_lints import slice_plan
from devkit_lints.changed_files import BaseError, ChangedFile, changed_files, git, merge_base
from devkit_lints.settings import ConfigError, typed_table

EXIT_OK, EXIT_OVER, EXIT_ERROR = 0, 1, 2
DEFAULTS = {"lines": 300, "ids": 1, "ref_pattern": r"[A-Z]+-[MS]\d+", "plan": "out/slice-plan.md"}
OVERRIDE = re.compile(r"^slice-override:[ \t]*\S", re.MULTILINE)
TEST_SUFFIXES = ("_test.py", ".test.ts", ".spec.ts", ".test.js", ".spec.js")
LOCK_NAMES = {"uv.lock", "poetry.lock", "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "Cargo.lock"}
DOC_SUFFIXES = {".md", ".rst", ".txt", ".docx", ".pdf"}
DATA_SUFFIXES = {".json", ".jsonl", ".yaml", ".yml", ".csv", ".xml"}
TEST_DIRS = {"tests", "fixtures"}
DOC_DIRS = {"docs", "spec"}
DATA_DIRS = {"data", "synthetic"}


@dataclass(frozen=True)
class Budget:
    lines: int
    ids: int
    ref_pattern: str
    plan: Path


@dataclass(frozen=True)
class Report:
    base: str
    files: list[tuple[ChangedFile, str]]
    lines: int
    ids: list[str]
    budget: Budget
    overridden: bool

    @property
    def over(self) -> list[str]:
        found = []
        if self.lines > self.budget.lines:
            found.append(f"lines {self.lines} > {self.budget.lines}")
        if len(self.ids) > self.budget.ids:
            found.append(f"requirement ids {len(self.ids)} > {self.budget.ids}")
        return found


def load_budget(root: Path) -> Budget:
    table = typed_table(root, "slice", DEFAULTS)
    lines, ids = table["lines"], table["ids"]
    if lines < 0 or ids < 0 or isinstance(lines, float) or isinstance(ids, float):
        raise ConfigError("devkit.toml [slice] lines and ids must be whole numbers of 0 or more")
    try:
        re.compile(table["ref_pattern"])
    except re.error:
        raise ConfigError("devkit.toml [slice] ref_pattern must be a regular expression") from None
    return Budget(lines, ids, table["ref_pattern"], Path(table["plan"]))


def kind(path: str) -> str:
    parts = Path(path).parts
    name, suffix = parts[-1], Path(path).suffix
    if name in LOCK_NAMES or suffix == ".lock":
        return "lock"
    if name.startswith("test_") or name.endswith(TEST_SUFFIXES) or TEST_DIRS & set(parts):
        return "test"
    if suffix in DOC_SUFFIXES or DOC_DIRS & set(parts[:-1]):
        return "doc"
    if suffix in DATA_SUFFIXES or DATA_DIRS & set(parts[:-1]):
        return "data"
    return "production"


def _added_text(root: Path, point: str, changed: ChangedFile) -> str:
    if changed.untracked:
        return (root / changed.path).read_text(encoding="utf-8", errors="replace")
    diff = git(root, "diff", "-U0", "--no-renames", point, "--", changed.path)
    return "\n".join(ln[1:] for ln in diff.splitlines() if ln.startswith("+") and not ln.startswith("+++"))


def requirement_ids(root: Path, point: str, files: list[ChangedFile], ref_pattern: str) -> list[str]:
    marker = re.compile(rf"req\(\s*[\"']({ref_pattern})[\"']")
    found: set[str] = set()
    for changed in files:
        found.update(marker.findall(_added_text(root, point, changed)))
    return sorted(found)


def has_override(root: Path, plan: Path) -> bool:
    target = root / plan
    return target.is_file() and bool(OVERRIDE.search(target.read_text(encoding="utf-8", errors="replace")))


def build_report(root: Path, base: str) -> Report:
    budget = load_budget(root)
    point = merge_base(root, base)
    files = [(f, kind(f.path)) for f in changed_files(root, base)]
    tests = [f for f, k in files if k == "test"]
    lines = sum(f.added for f, k in files if k == "production")
    ids = requirement_ids(root, point, tests, budget.ref_pattern)
    return Report(base, files, lines, ids, budget, has_override(root, budget.plan))


def render(report: Report, report_only: bool) -> str:
    head = f"slice-check: base={report.base} lines={report.lines}/{report.budget.lines}"
    out = [f"{head} ids={len(report.ids)}/{report.budget.ids} files={len(report.files)}"]
    out += [f"  {k:<10} {f.added:>5} {f.path}" for f, k in report.files]
    out += [f"  ids: {', '.join(report.ids)}"] if report.ids else []
    if report.over:
        verdict = "override" if report.overridden else ("report only" if report_only else "FAIL")
        out.append(f"slice-check: {verdict}: " + "; ".join(report.over))
    else:
        out.append("slice-check: ok")
    return "\n".join(out)


def render_budget(root: Path, budget: Budget) -> str:
    has_table = isinstance(devkit_config.load(root).get("slice"), dict)
    source = slice_plan.SOURCE if has_table else "defaults, no [slice] table in devkit.toml"
    return f"lines: {budget.lines}\nids: {budget.ids}\nplan: {budget.plan}\nsource: {source}"


def check_plan_file(root: Path, name: str) -> int:
    budget = load_budget(root)
    target = root / name
    try:
        text = target.read_text(encoding="utf-8")
    except OSError as exc:
        raise BaseError(f"cannot read plan file {name}: {exc.strerror}") from None
    found = slice_plan.check_plan(text, budget.lines, budget.ids, budget.ref_pattern)
    for finding in found:
        print(finding.render(name))
    print(f"slice-plan: {len(found)} findings" if found else f"slice-plan: ok ({slice_plan.count_slices(text)} slices)")
    return EXIT_OVER if found else EXIT_OK


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Diff budget gate: one slice stays small and holds one requirement.")
    parser.add_argument("--base", default="HEAD")
    parser.add_argument("--report", action="store_true")
    parser.add_argument("--budget", action="store_true", help="print the [slice] budget and its source")
    parser.add_argument("--plan", help="check a slice plan file")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    try:
        if args.budget:
            print(render_budget(args.root, load_budget(args.root)))
            return EXIT_OK
        if args.plan:
            return check_plan_file(args.root, args.plan)
        report = build_report(args.root, args.base)
    except (BaseError, ConfigError) as exc:
        print(f"slice-check: {exc}", file=sys.stderr)
        return EXIT_ERROR
    print(render(report, args.report))
    failing = bool(report.over) and not report.overridden and not args.report
    return EXIT_OVER if failing else EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
