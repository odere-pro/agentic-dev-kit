"""CLI: python -m devkit_regcheck --reg gdpr|all --app <app>|all [--root DIR] [--strict].
`route --app <app> [--profile P]` prints the router table (see router.py).
`drift --app <app>` marks review answers STALE when their cited file or line is gone (see drift.py).

Apps come from `[project] apps` in `devkit.toml`. Exit 2 when a check cannot run (status ERROR).
Exit 1 when a rule fails, or, with --strict, when a review rule is still open. A WARN never changes the exit
code. The last line counts the checks that ran.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import devkit_config
from devkit_regcheck.config import Config
from devkit_regcheck.core import Ctx, Finding, declared_ids, load_declared, run_rules
from devkit_regcheck.drift import drift_main
from devkit_regcheck.router import route_main
from devkit_regcheck.rules import REGISTRY

CODE_STATUSES = ("PASS", "FAIL", "WARN")


def check_app(cfg: Config, app: str, reg: str) -> list[Finding]:
    declared = load_declared(cfg, app)
    if declared is None:
        return [Finding("CASE-01", "FAIL", "regulations file missing", cfg.text("regulations").format(app=app))]
    ids = declared_ids(declared)
    targets = ids if reg == "all" else [reg]
    out: list[Finding] = []
    for rid in targets:
        if rid not in ids:
            out.append(Finding(f"{rid.upper()}-00", "SKIP", f"{rid} not declared for {app}"))
            continue
        out.extend(run_rules(REGISTRY[rid], Ctx(cfg=cfg, app=app, declared=declared)))
    return out


def format_finding(f: Finding) -> list[str]:
    if f.status in ("FAIL", "WARN"):
        lines = [f"{f.where or '-'}: {f.rule} {f.severity or 'high'} {f.detail}"]
        lines += [f"  why: {f.why}"] if f.why else []
        lines += [f"  fix: {f.fix}"] if f.fix else []
        lines += [f"  human: {f.human}"] if f.human else []
        return lines
    where = f"  ({f.where})" if f.where else ""
    return [f"{f.status:8} {f.rule:8} {f.detail}{where}"]


def summary_line(total: dict[str, int]) -> str:
    summary = ", ".join(f"{k} {v}" for k, v in sorted(total.items())) or "nothing checked"
    checks = sum(total.get(k, 0) for k in CODE_STATUSES)
    failed, errors = total.get("FAIL", 0), total.get("ERROR", 0)
    if errors:
        verdict = f"{errors} checks could not run; the result is not valid"
    else:
        verdict = f"{failed} violations found" if failed else f"no violations found by these {checks} checks"
    return f"regcheck: {summary}; {verdict}."


def main(argv: list[str] | None = None) -> int:
    args_in = sys.argv[1:] if argv is None else argv
    if args_in[:1] == ["route"]:
        return route_main(args_in[1:])
    if args_in[:1] == ["drift"]:
        return drift_main(args_in[1:])
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--reg", default="all", choices=["all", *REGISTRY])
    ap.add_argument("--app", default="all")
    ap.add_argument("--root", type=Path, default=None)
    ap.add_argument("--strict", action="store_true", help="exit 1 when a review rule is still open")
    args = ap.parse_args(args_in)
    root = (args.root or devkit_config.project_root()).resolve()
    known = devkit_config.apps(root)
    if args.app != "all" and args.app not in known:
        print(f"regcheck: unknown app {args.app}; [project] apps in devkit.toml lists: {', '.join(known) or 'none'}")
        return 2
    cfg = Config.for_root(root)
    total: dict[str, int] = {}
    for app in known if args.app == "all" else [args.app]:
        print(f"== {app}")
        for f in check_app(cfg, app, args.reg):
            total[f.status] = total.get(f.status, 0) + 1
            print("\n".join(format_finding(f)))
    print(summary_line(total))
    if total.get("ERROR"):
        return 2
    return 1 if total.get("FAIL") or (args.strict and total.get("REVIEW")) else 0


if __name__ == "__main__":
    sys.exit(main())
