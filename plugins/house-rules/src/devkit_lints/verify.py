from __future__ import annotations

import argparse
import os
import shlex
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from devkit_lints.changed_files import BaseError, ChangedFile, changed_files
from devkit_lints.settings import ConfigError, typed_table

EXIT_OK, EXIT_FAIL, EXIT_ERROR = 0, 1, 2
NOT_FOUND = 127
SHOWN_FILES = 5
TAIL_WIDTH = 100
KIND_ORDER = ("python", "test", "markdown", "skill", "data")
PLUGIN_SRC = Path(__file__).resolve().parents[1]
PLUGIN_PREFIX = ("python3", "-m")
PLUGIN_PACKAGES = ("devkit_lints.", "devkit_privacy.")
DEFAULTS: dict[str, Any] = {
    "python": ["python3 -m devkit_lints.lint_code", "python3 -m devkit_lints.lint_size"],
    "test": ["python3 -m devkit_lints.lint_tests"],
    "markdown": ["python3 -m devkit_lints.lint_style", "python3 -m devkit_lints.lint_links"],
    "skill": ["python3 -m devkit_lints.skill_lint"],
    "data": ["python3 -m devkit_privacy.scan"],
    "full": "",
}
NO_GATE = "set [verify] full in devkit.toml"
NO_TESTS = "Left: the project tests did not run; set [verify] python and full in devkit.toml"
SKILL_DIRS = {"skills", "agents", "evals"}
DATA_DIRS = {"fixtures", "data", "synthetic"}
DATA_SUFFIXES = {".json", ".jsonl", ".yaml", ".yml", ".csv", ".xml", ".toml"}
TEST_SUFFIX = "_test.py"


@dataclass(frozen=True)
class Result:
    code: int
    output: str


Runner = Callable[[str, Path], Result]
Finder = Callable[[Path, str], list[ChangedFile]]


def kinds(path: str) -> tuple[str, ...]:
    parts = Path(path).parts
    name, suffix = parts[-1], Path(path).suffix
    folders = set(parts[:-1])
    found = {
        "python": suffix == ".py",
        "test": (suffix == ".py" and (name.startswith("test_") or name.endswith(TEST_SUFFIX))) or "tests" in folders,
        "markdown": suffix == ".md",
        "skill": bool(SKILL_DIRS & folders),
        "data": suffix in DATA_SUFFIXES or bool(DATA_DIRS & folders),
    }
    return tuple(k for k in KIND_ORDER if found[k])


def load_commands(root: Path) -> dict[str, Any]:
    table = typed_table(root, "verify", DEFAULTS)
    for key, value in table.items():
        listed = [] if key == "full" else value
        if key not in DEFAULTS or any(not item.strip() for item in listed):
            raise ConfigError(f"devkit.toml [verify] {key} must hold commands that are not blank")
    return table


def plan_commands(table: dict[str, Any], files: list[ChangedFile], run_all: bool) -> list[str]:
    if run_all and table["full"].strip():
        return [table["full"]]
    wanted = set(KIND_ORDER) if run_all else {k for f in files for k in kinds(f.path)}
    ordered = [cmd for kind in KIND_ORDER if kind in wanted for cmd in table[kind]]
    return list(dict.fromkeys(ordered))


def command_argv_env(command: str) -> tuple[list[str], dict[str, str] | None]:
    argv = shlex.split(command)
    if tuple(argv[:2]) != PLUGIN_PREFIX or len(argv) < 3 or not argv[2].startswith(PLUGIN_PACKAGES):
        return argv, None
    paths = [str(PLUGIN_SRC), *filter(None, os.environ.get("PYTHONPATH", "").split(os.pathsep))]
    return [sys.executable, *argv[1:]], {**os.environ, "PYTHONPATH": os.pathsep.join(paths)}


def run_command(command: str, root: Path) -> Result:
    argv, env = command_argv_env(command)
    try:
        done = subprocess.run(argv, cwd=root, env=env, capture_output=True, text=True, check=False)
    except FileNotFoundError:
        return Result(NOT_FOUND, f"{command}: command not found")
    return Result(done.returncode, done.stdout + done.stderr)


def tail(output: str) -> str:
    lines = [ln.strip() for ln in output.splitlines() if ln.strip()]
    return lines[-1][:TAIL_WIDTH] if lines else "ok"


def header(files: list[ChangedFile]) -> str:
    shown = [f.path for f in files[:SHOWN_FILES]]
    if len(files) > SHOWN_FILES:
        shown.append(f"+{len(files) - SHOWN_FILES} more")
    return f"verify: {len(files)} files changed" + (f" ({', '.join(shown)})" if shown else "")


def report_line(command: str, result: Result) -> str:
    if result.code == 0:
        return f"PASS {command} ({tail(result.output)})"
    return f"FAIL {command}: {tail(result.output)}"


def left_line(files: list[ChangedFile], commands: list[str], failed: list[str], full: str) -> str:
    if failed:
        return "Left: fix the failed checks and run them again: " + ", ".join(failed)
    gate = f"run {full}" if full.strip() else NO_GATE
    if files and not commands:
        return f"Left: no check maps to these files; {gate}"
    if commands and not full.strip():
        return NO_TESTS
    return "Left: nothing"


def main(
    argv: list[str] | None = None,
    runner: Runner = run_command,
    finder: Finder = changed_files,
    out: Callable[[str], object] = print,
) -> int:
    parser = argparse.ArgumentParser(description="Map the changed files to checks, run each once and report.")
    parser.add_argument("--base", default="HEAD")
    parser.add_argument("--all", action="store_true", help="run the full gate command only")
    parser.add_argument("--list", action="store_true", help="print the commands and run nothing")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    try:
        table = load_commands(args.root)
        files = finder(args.root, args.base)
    except (BaseError, ConfigError) as exc:
        print(f"verify: {exc}", file=sys.stderr)
        return EXIT_ERROR
    commands = plan_commands(table, files, args.all)
    out(header(files))
    if args.list:
        for command in commands:
            out(command)
        return EXIT_OK
    results = [(c, runner(c, args.root)) for c in commands]
    for command, result in results:
        out(report_line(command, result))
    failed = [c for c, r in results if r.code != 0]
    out(left_line(files, commands, failed, table["full"]))
    return EXIT_FAIL if failed else EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
