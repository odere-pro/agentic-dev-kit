from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.req("R5-M1")

PLUGINS = Path(__file__).resolve().parents[3]
WITH_SRC = sorted(p.name for p in PLUGINS.iterdir() if (p / "src").is_dir())
SKIP_MODULES = frozenset({"__main__", "__init__", "conftest", "red_green"})
NO_HELP = frozenset({"devkit_lints.ste_import"})
TIMEOUT = 60


def _is_test(path: Path) -> bool:
    return path.name.startswith("test_") or path.name.endswith("_test.py")


def _packages(src: Path) -> list[Path]:
    return sorted(p for p in src.iterdir() if p.is_dir() and any(p.glob("*.py")))


def _modules(package: Path) -> list[str]:
    return [
        ".".join((package.name, *path.relative_to(package).with_suffix("").parts))
        for path in sorted(package.rglob("*.py"))
        if "__pycache__" not in path.parts and not _is_test(path) and path.stem not in SKIP_MODULES
    ]


def _entries(package: Path) -> list[str]:
    mains = [m for m in _modules(package) if '__name__ == "__main__"' in _source(package, m)]
    own = [package.name] if (package / "__main__.py").is_file() else []
    return [m for m in [*mains, *own] if m not in NO_HELP]


def _source(package: Path, module: str) -> str:
    return package.parent.joinpath(*module.split(".")).with_suffix(".py").read_text(encoding="utf-8")


def _env(src: Path) -> dict[str, str]:
    return {"PATH": os.environ.get("PATH", ""), "PYTHONPATH": str(src), "HOME": str(src), "PYTHONHASHSEED": "0"}


def _run(args: list[str], src: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-S", *args],
        cwd=src,
        env=_env(src),
        capture_output=True,
        text=True,
        timeout=TIMEOUT,
        check=False,
    )


def _alone(plugin: str, tmp_path: Path) -> Path:
    target = tmp_path / plugin
    shutil.copytree(PLUGINS / plugin, target, ignore=shutil.ignore_patterns("__pycache__", ".git"))
    return target / "src"


def test_each_plugin_with_a_src_folder_is_found() -> None:
    assert {"pii-guard", "reg-check", "house-rules", "eval-kit", "work-log"} <= set(WITH_SRC)


@pytest.mark.parametrize("plugin", WITH_SRC)
def test_every_module_imports_from_its_own_plugin_folder_alone(plugin: str, tmp_path: Path) -> None:
    src = _alone(plugin, tmp_path)
    names = [m for package in _packages(src) for m in _modules(package)]
    done = _run(["-c", "import importlib, sys\nfor n in sys.argv[1:]:\n    importlib.import_module(n)", *names], src)
    assert done.returncode == 0, done.stderr[-400:]


@pytest.mark.parametrize("plugin", WITH_SRC)
def test_every_command_of_a_plugin_answers_help_from_its_own_folder_alone(plugin: str, tmp_path: Path) -> None:
    src = _alone(plugin, tmp_path)
    entries = [e for package in _packages(src) for e in _entries(package)]
    assert entries
    failed = [e for e in entries if _run(["-m", e, "--help"], src).returncode != 0]
    assert failed == []
