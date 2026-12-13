from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import devkit_config
from devkit_regcheck.config import Config
from devkit_regcheck.core import Ctx, Finding
from devkit_regcheck.drift import Drift, drift_answers
from devkit_regcheck.profile import ProfileError
from devkit_regcheck.router import route_app
from devkit_regcheck.runner import check_app

CODE_STATUSES = ("PASS", "FAIL", "WARN")


@dataclass(frozen=True)
class Report:
    lines: list[str]
    code: int


def _count(found: list[Finding], status: str) -> int:
    return sum(1 for f in found if f.status == status)


def _open_reasons(found: list[Finding], stale: int, strict: bool) -> list[str]:
    review = _count(found, "REVIEW") if strict else 0
    return [
        *([f"stale answers: {stale}"] if stale else []),
        *([f"open review rows under --strict: {review}"] if review else []),
    ]


def _verdict(found: list[Finding], stale: int, strict: bool) -> str:
    errors, failed = _count(found, "ERROR"), _count(found, "FAIL")
    if errors:
        return f"{errors} checks could not run; the result is not valid"
    reasons = _open_reasons(found, stale, strict)
    if failed:
        return "; ".join([f"violations found: {failed}", *reasons])
    if reasons:
        return "not passed: " + "; ".join(reasons)
    return f"no violations found by these {sum(_count(found, s) for s in CODE_STATUSES)} checks"


def _exit_code(found: list[Finding], stale: int, strict: bool) -> int:
    if _count(found, "ERROR"):
        return 2
    return 1 if _count(found, "FAIL") or stale or (strict and _count(found, "REVIEW")) else 0


def build_report(app: str, found: list[Finding], drift: list[Drift], missing: list[str], strict: bool) -> Report:
    fails = [f"fail: {f.rule}, {f.where or '-'}, {f.fix or f.detail}" for f in found if f.status == "FAIL"]
    warns = [f"warn: {f.rule}, {f.human or f.detail}" for f in found if f.status == "WARN"]
    errors = [f"error: {f.rule}, {f.detail}" for f in found if f.status == "ERROR"]
    stale = sum(1 for d in drift if d.state == "STALE")
    lines = [
        f"compliance-review on {app}",
        *(fails or ["fail: none"]),
        *(warns or ["warn: none"]),
        *errors,
        f"review open: {_count(found, 'REVIEW')}    stale: {stale}",
        f"not declared but applies: {', '.join(missing) or 'none'}",
        _verdict(found, stale, strict),
    ]
    return Report(lines, _exit_code(found, stale, strict))


def review_main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(
        prog="devkit_regcheck review",
        description="One pass: the router, every declared document and the drift check, joined in one report.",
    )
    ap.add_argument("--app", required=True)
    ap.add_argument("--root", type=Path, default=None)
    ap.add_argument("--strict", action="store_true", help="exit 1 when a review rule is still open")
    args = ap.parse_args(argv)
    root = (args.root or devkit_config.project_root()).resolve()
    known = devkit_config.apps(root)
    if args.app not in known:
        print(f"review: unknown app {args.app}; [project] apps in devkit.toml lists: {', '.join(known) or 'none'}")
        return 2
    cfg = Config.for_root(root)
    try:
        routed = route_app(cfg, args.app)
    except ProfileError as err:
        print(f"review: {err}")
        return 2
    report = build_report(
        args.app,
        check_app(cfg, args.app, "all"),
        drift_answers(Ctx(cfg=cfg, app=args.app)),
        routed.missing,
        args.strict,
    )
    print("\n".join(report.lines))
    return report.code
