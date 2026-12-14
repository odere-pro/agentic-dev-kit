from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

from devkit_lints import eval_snapshot, lint_style, resolve_root, skill_standard, ste_rules
from devkit_lints.eval_render import evals_folder, make_target, render_evals
from devkit_lints.skill_lint import plugins
from devkit_lints.skill_render import example_paths, render_skill
from devkit_lints.skill_spec import Command, Spec, SpecError, load

DEVKIT_MK = "docs/devkit.mk"
TIMEOUT_S = 60
DRY_OUTPUT = (0, "(dry run: the command did not run)")


def run_example(spec: Spec, command: Command) -> tuple[int, str]:
    env = {**os.environ, "PYTHONPATH": str(spec.plugin_root / "src"), "COLUMNS": "100"}
    done = subprocess.run(
        [sys.executable, "-m", command.module, *command.args],
        cwd=spec.plugin_root,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=TIMEOUT_S,
    )
    return done.returncode, done.stdout.rstrip("\n")


def _runs(spec: Spec, dry: bool) -> dict[str, tuple[int, str]]:
    runs = {}
    for rel, command in example_paths(spec):
        new = not (spec.plugin_root / rel).is_file()
        runs[rel] = run_example(spec, command) if new and not dry else DRY_OUTPUT
    return runs


def planned(spec: Spec, dry: bool = False) -> dict[str, str]:
    return {**render_skill(spec, _runs(spec, dry)), **render_evals(spec)}


def write(spec: Spec, root: Path, dry: bool) -> list[str]:
    lines = []
    for rel, text in sorted(planned(spec, dry).items()):
        path = spec.plugin_root / rel
        shown = path.relative_to(root).as_posix()
        if path.exists():
            lines.append(f"KEEP {shown}")
            continue
        lines.append(f"{'PLAN' if dry else 'WRITE'} {shown}")
        if not dry:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
    return lines + _write_mk(spec, root, dry) + _record(spec, root, dry)


def _record(spec: Spec, root: Path, dry: bool) -> list[str]:
    snapshot = eval_snapshot.SNAPSHOT
    if spec.plugin_root.parent != eval_snapshot.PLUGINS or not snapshot.is_file():
        return []
    case = spec.plugin_root / evals_folder(spec) / f"{spec.name}-behaviour"
    shown = snapshot.relative_to(root).as_posix()
    if dry:
        return [f"PLAN {shown}"]
    try:
        return [f"{'WRITE' if eval_snapshot.record(case, snapshot) else 'KEEP'} {shown}"]
    except (eval_snapshot.ScaffoldError, OSError) as exc:
        return [f"FAIL eval-snapshot: {exc}"]


def _write_mk(spec: Spec, root: Path, dry: bool) -> list[str]:
    mk = root / DEVKIT_MK
    if not any(c.make_target for c in spec.commands) or not mk.is_file():
        return []
    held = mk.read_text(encoding="utf-8")
    added = make_target(spec, held)
    if not added:
        return [f"KEEP {DEVKIT_MK}"]
    if not dry:
        mk.write_text(held.rstrip("\n") + "\n" + added, encoding="utf-8")
    return [f"{'PLAN' if dry else 'WRITE'} {DEVKIT_MK}"]


def _style(root: Path, spec: Spec) -> list[str]:
    level, vocab = lint_style.ste_settings(root)
    glossary, keep = ste_rules.project_terms(root)
    found = []
    for md in sorted(spec.skill_dir.rglob("*.md")):
        found += lint_style.check_text(
            md.read_text(encoding="utf-8"), md.relative_to(root).as_posix(), level, vocab, glossary, keep
        )
    return [str(p) for p in found]


def checks(root: Path, spec: Spec) -> list[str]:
    every = plugins(root)
    plugin = next(p for p in every if p.root == spec.plugin_root)
    results = {
        "skill-standard": skill_standard.skill_gaps(root, plugin, every, spec.name),
        "lint-style": _style(root, spec),
    }
    lines = []
    for name, found in results.items():
        lines += [f"FAIL {name}: {p}" for p in found] or [f"PASS {name}"]
    return lines


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Make a marketplace skill at the skill standard, or add its missing parts."
    )
    ap.add_argument("--spec", type=Path, required=True)
    ap.add_argument("--root", type=Path, default=None)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    root = resolve_root(args.root)
    try:
        spec = load(args.spec, root)
    except SpecError as exc:
        print(exc, file=sys.stderr)
        return 2
    try:
        lines = write(spec, root, args.dry_run)
    except subprocess.TimeoutExpired as exc:
        print(
            f"skill-new: the example command ran for more than {exc.timeout:g} s; nothing was written", file=sys.stderr
        )
        return 2
    lines += [] if args.dry_run else checks(root, spec)
    for line in lines:
        print(line)
    failed = sum(line.startswith("FAIL") for line in lines)
    print(f"skill-new: {spec.plugin}:{spec.name}, {failed} checks failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
