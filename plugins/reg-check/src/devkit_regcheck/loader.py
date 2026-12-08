"""Run the target models loader in a child process, so the dev-kit interpreter never imports target code."""

from __future__ import annotations

import os
import subprocess
import sys

from devkit_regcheck.core import Ctx, Finding

LOADER_TIMEOUT_S = 60
EXIT_NOT_IMPORTABLE = 3
LOADER_CHILD = """
import importlib, sys
from pathlib import Path
module, func, path = sys.argv[1:4]
try:
    load = getattr(importlib.import_module(module), func)
except (ImportError, AttributeError) as exc:
    print(exc, file=sys.stderr)
    sys.exit(3)
try:
    load(Path(path))
except ImportError as exc:
    print(exc, file=sys.stderr)
    sys.exit(3)
except Exception as exc:
    print(exc, file=sys.stderr)
    sys.exit(1)
"""


def load_models(ctx: Ctx, rule: str) -> list[Finding]:
    """Run the target loader in a child process. An import failure is ERROR; an error on the file is FAIL."""
    models, loader = ctx.cfg.path("models"), ctx.cfg.text("models_loader")
    if models is None or not loader:
        return [Finding(rule, "FAIL", "set [regcheck] models and models_loader in devkit.toml", "devkit.toml")]
    module, _, func = loader.partition(":")
    dirs = ctx.cfg.paths("loader_paths") or ctx.cfg.paths("code_dirs")
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(str(d) for d in dirs)}
    try:
        run = subprocess.run(
            [sys.executable, "-c", LOADER_CHILD, module, func, str(models)],
            cwd=ctx.root,
            env=env,
            capture_output=True,
            text=True,
            timeout=LOADER_TIMEOUT_S,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return [Finding(rule, "ERROR", "loader not importable: the loader did not finish", ctx.rel(models))]
    if run.returncode == EXIT_NOT_IMPORTABLE:
        why = (run.stderr.strip().splitlines() or ["import failed"])[-1]
        return [Finding(rule, "ERROR", f"loader not importable: {why}", "devkit.toml")]
    if run.returncode != 0:
        why = (run.stderr.strip().splitlines() or ["loader failed"])[-1]
        return [Finding(rule, "FAIL", f"{models.name}: {why}", ctx.rel(models))]
    return []
