from __future__ import annotations

import argparse
import importlib.util
import re
import shutil
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import devkit_config
from devkit_privacy import scan

Run = Callable[[list[str], Path], tuple[int, str]]
NOT_RUN = 127
LEAK_COUNT = re.compile(r"leaks found:\s*(\d+)")
GDPR_COUNT = re.compile(r"\b(PASS|REVIEW|FAIL)\s+(\d+)")
GITLEAKS = ["gitleaks", "dir", ".", "--no-banner", "--redact"]
HIDDEN = ["git", "ls-files", "-ci", "--exclude-standard"]
REGCHECK_ARGS = ["-m", "devkit_regcheck", "--reg", "gdpr", "--app", "all"]
REGCHECK_PLUGIN = "reg-check"
FROM_SOURCE = (
    "import runpy, sys; sys.path.insert(0, sys.argv.pop(1)); "
    "runpy.run_module('devkit_regcheck', run_name='__main__', alter_sys=True)"
)
VERSION_PART = re.compile(r"\d+")
REGULATIONS = {"regulations": "{app}/spec/regulations.yaml"}
DISCLAIMER = "This is not a compliance statement."


@dataclass(frozen=True)
class Report:
    pii: list[tuple[str, int, str]]
    leaks: int | None
    hidden: list[str] | None
    gdpr: dict[str, int] | str
    bad_run: str = ""

    def gdpr_fail(self) -> int:
        return self.gdpr.get("FAIL", 0) if isinstance(self.gdpr, dict) else 0

    def findings(self) -> int:
        return len(self.pii) + (self.leaks or 0) + len(self.hidden or []) + self.gdpr_fail()


def run_command(argv: list[str], cwd: Path) -> tuple[int, str]:
    try:
        done = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, check=False)
    except OSError:
        return NOT_RUN, ""
    return done.returncode, done.stdout + done.stderr


def leak_count(run: Run, root: Path) -> int:
    code, text = run(GITLEAKS, root)
    if code == 0:
        return 0
    found = LEAK_COUNT.search(text)
    return int(found.group(1)) if found else 1


def hidden_files(run: Run, root: Path) -> list[str] | None:
    code, text = run(HIDDEN, root)
    if code != 0:
        return None
    return [line for line in text.splitlines() if line and not line.endswith(".gitkeep")]


def has_regulations(root: Path) -> bool:
    pattern = str(devkit_config.table(root, "regcheck", REGULATIONS)["regulations"])
    if not pattern:
        return False
    return any((root / pattern.replace("{app}", app)).is_file() for app in devkit_config.apps(root))


def plugin_root() -> Path:
    return Path(__file__).resolve().parents[2]


def version_key(folder: Path) -> tuple[list[int], str]:
    return [int(part) for part in VERSION_PART.findall(folder.name)], folder.name


def sibling_src(own_root: Path, name: str) -> Path | None:
    repo = own_root.parent / name / "src"
    if repo.is_dir():
        return repo
    versions = [folder for folder in (own_root.parent.parent / name).glob("*") if (folder / "src").is_dir()]
    return max(versions, key=version_key) / "src" if versions else None


def regcheck_argv(src: Path | None) -> list[str]:
    if src is None:
        return [sys.executable, *REGCHECK_ARGS]
    return [sys.executable, "-c", FROM_SOURCE, str(src), *REGCHECK_ARGS[2:]]


def gdpr_counts(run: Run, root: Path, src: Path | None) -> tuple[dict[str, int] | None, str]:
    _, text = run(regcheck_argv(src), root)
    counts = {kind: int(n) for kind, n in GDPR_COUNT.findall(text.splitlines()[-1] if text.strip() else "")}
    if not counts:
        return None, f"regcheck gave no summary line: {text.strip().splitlines()[-1:] or ['no output']}"
    return {kind: counts.get(kind, 0) for kind in ("PASS", "REVIEW", "FAIL")}, ""


@dataclass(frozen=True)
class Finders:
    has_tool: Callable[[str], bool]
    has_module: Callable[[str], bool]
    find_regcheck: Callable[[], Path | None]


def gdpr_step(run: Run, root: Path, finders: Finders) -> tuple[dict[str, int] | str, str]:
    on_path = finders.has_module("devkit_regcheck")
    src = None if on_path else finders.find_regcheck()
    if not on_path and src is None:
        return "skipped: reg-check not installed", ""
    if not has_regulations(root):
        return "skipped: no regulations file", ""
    counts, error = gdpr_counts(run, root, src)
    return (counts, "") if counts is not None else ("error: no summary line", error)


def build_report(root: Path, run: Run, finders: Finders) -> Report:
    has_tool = finders.has_tool
    gdpr, bad = gdpr_step(run, root, finders)
    return Report(
        pii=scan.scan(root),
        leaks=leak_count(run, root) if has_tool("gitleaks") else None,
        hidden=hidden_files(run, root),
        gdpr=gdpr,
        bad_run=bad,
    )


def gdpr_text(gdpr: dict[str, int] | str) -> str:
    if isinstance(gdpr, str):
        return gdpr
    return f"PASS {gdpr['PASS']}, REVIEW {gdpr['REVIEW']}, FAIL {gdpr['FAIL']}"


def render(report: Report) -> list[str]:
    secrets = "skipped: gitleaks not installed" if report.leaks is None else f"{report.leaks} leaks"
    hidden = "skipped: git not available" if report.hidden is None else str(len(report.hidden))
    result = (
        f"Result: no personal data found by these checks. {DISCLAIMER}"
        if report.findings() == 0
        else f"Result: {report.findings()} finding{'' if report.findings() == 1 else 's'}. {DISCLAIMER}"
    )
    return [
        "check-privacy",
        f"1 pii-scan   {len(report.pii)}",
        f"2 secrets    {secrets}",
        f"3 hidden     {hidden}",
        f"4 gdpr       {gdpr_text(report.gdpr)}",
        *(f"{file}:{line}: {kind}" for file, line, kind in report.pii),
        *(f"hidden: {name}" for name in report.hidden or []),
        result,
    ]


def main(
    argv: list[str] | None = None,
    run: Run = run_command,
    has_tool: Callable[[str], bool] = lambda name: shutil.which(name) is not None,
    has_module: Callable[[str], bool] = lambda name: importlib.util.find_spec(name) is not None,
    find_regcheck: Callable[[], Path | None] = lambda: sibling_src(plugin_root(), REGCHECK_PLUGIN),
) -> int:
    ap = argparse.ArgumentParser(
        description="Run the counts-only privacy checks: PII scan, secrets, hidden tracked files and GDPR rules."
    )
    ap.add_argument("--root", type=Path, default=None)
    args = ap.parse_args(argv)
    root = (args.root or devkit_config.project_root()).resolve()
    if not root.is_dir():
        print(f"check-privacy: root is not a folder: {root}")
        return 2
    report = build_report(root, run, Finders(has_tool, has_module, find_regcheck))
    print("\n".join(render(report)))
    if report.bad_run:
        print(f"check-privacy: {report.bad_run}")
        return 2
    return 1 if report.findings() else 0


if __name__ == "__main__":
    sys.exit(main())
