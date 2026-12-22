from __future__ import annotations

from devkit_regcheck.config import Config
from devkit_regcheck.core import Ctx, Finding, declared_ids, load_declared, run_rules
from devkit_regcheck.rules import REGISTRY


def check_app(cfg: Config, app: str, reg: str) -> list[Finding]:
    declared = load_declared(cfg, app)
    if declared is None:
        return [Finding("CASE-01", "FAIL", "regulations file missing", cfg.text("regulations").format(app=app))]
    ids = declared_ids(declared)
    targets = ids if reg == "all" else [reg]
    ctx = Ctx(cfg=cfg, app=app, declared=declared)
    out: list[Finding] = []
    for rid in targets:
        if rid not in ids:
            out.append(Finding(f"{rid.upper()}-00", "SKIP", f"{rid} not declared for {app}"))
            continue
        out.extend(run_rules(REGISTRY[rid], ctx))
    return out
