"""RC-15: mark a written review answer STALE when the file or line it cites is gone or has changed.

A citation is `path:line`, or `path:line#hash` where hash is `line_hash` of that line. The path is relative
to the project root. Without a hash, only the file and the line number are checked.
"""

from __future__ import annotations

import argparse
import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

import devkit_config
from devkit_regcheck.config import Config
from devkit_regcheck.core import Ctx, answers

CITE = re.compile(r"([\w./-]+\.\w+):(\d+)(?:#([0-9a-f]{8}))?")
HASH_LENGTH = 8


@dataclass(frozen=True)
class Drift:
    rule: str
    state: str
    cite: str = ""
    reason: str = ""


def line_hash(line: str) -> str:
    return hashlib.sha256(line.strip().encode("utf-8")).hexdigest()[:HASH_LENGTH]


def _check_cite(root: Path, path: str, number: int, digest: str) -> str:
    target = root / path
    if not target.is_file():
        return "file is gone"
    lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
    if number < 1 or number > len(lines):
        return "line is gone"
    if digest and line_hash(lines[number - 1]) != digest:
        return "line changed"
    return ""


def drift_answers(ctx: Ctx) -> list[Drift]:
    out: list[Drift] = []
    for rule, text in answers(ctx).items():
        cites = CITE.findall(text)
        if not cites:
            out.append(Drift(rule, "UNCITED"))
            continue
        stale = [
            Drift(rule, "STALE", f"{p}:{n}", reason)
            for p, n, d in cites
            if (reason := _check_cite(ctx.root, p, int(n), d))
        ]
        out.extend(stale or [Drift(rule, "FRESH")])
    return out


def format_drift(d: Drift) -> str:
    if d.state == "STALE":
        return f"STALE {d.rule} {d.cite} {d.reason}"
    return f"{d.state} {d.rule}"


def drift_main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="devkit_regcheck drift", description=__doc__)
    ap.add_argument("--app", required=True)
    ap.add_argument("--root", type=Path, default=None)
    args = ap.parse_args(argv)
    root = (args.root or devkit_config.project_root()).resolve()
    known = devkit_config.apps(root)
    if args.app not in known:
        print(f"regcheck: unknown app {args.app}; [project] apps in devkit.toml lists: {', '.join(known) or 'none'}")
        return 2
    found = drift_answers(Ctx(cfg=Config.for_root(root), app=args.app))
    for d in found:
        print(format_drift(d))
    stale_rules = {d.rule for d in found if d.state == "STALE"}
    uncited = {d.rule for d in found if d.state == "UNCITED"}
    fresh = {d.rule for d in found} - stale_rules - uncited
    print(f"drift: {len(fresh)} fresh, {len(stale_rules)} stale, {len(uncited)} uncited.")
    return 1 if stale_rules else 0
