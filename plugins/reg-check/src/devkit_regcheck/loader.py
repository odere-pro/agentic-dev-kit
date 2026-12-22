from __future__ import annotations

import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from devkit_regcheck.config import Config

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


@dataclass(frozen=True)
class LoaderProblem:
    status: Literal["FAIL", "ERROR"]
    detail: str
    where: Path


def run_loader(cfg: Config) -> LoaderProblem | None:
    settings = cfg.root / "devkit.toml"
    models, loader = cfg.path("models"), cfg.text("models_loader")
    if models is None or not loader:
        return LoaderProblem("FAIL", "set [regcheck] models and models_loader in devkit.toml", settings)
    module, _, func = loader.partition(":")
    dirs = cfg.paths("loader_paths") or cfg.paths("code_dirs")
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(str(d) for d in dirs)}
    try:
        run = subprocess.run(
            [sys.executable, "-c", LOADER_CHILD, module, func, str(models)],
            cwd=cfg.root,
            env=env,
            capture_output=True,
            text=True,
            timeout=LOADER_TIMEOUT_S,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return LoaderProblem("ERROR", "loader not importable: the loader did not finish", models)
    if run.returncode == EXIT_NOT_IMPORTABLE:
        why = (run.stderr.strip().splitlines() or ["import failed"])[-1]
        return LoaderProblem("ERROR", f"loader not importable: {why}", settings)
    if run.returncode != 0:
        why = (run.stderr.strip().splitlines() or ["loader failed"])[-1]
        return LoaderProblem("FAIL", f"{models.name}: {why}", models)
    return None
