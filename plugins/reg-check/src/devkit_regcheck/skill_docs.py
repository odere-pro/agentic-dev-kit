from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from string import Template

from devkit_regcheck.rules import REGISTRY
from devkit_regcheck.skills import META, SKILLS

PLUGIN = SKILLS.parent
DEMO = PLUGIN / "tests/fixtures/demo"
DEMO_APP = "app"
README_TEMPLATE = Path(__file__).with_name("readme.md.tmpl")
EXAMPLE_TEMPLATE = Path(__file__).with_name("example.md.tmpl")
PACKAGE = "src/devkit_regcheck"
EXTRA_CODE = {"ai-act": (("ai_inventory.py", "test_ai_inventory.py"),)}
TIMEOUT_S = 60


def readme_path(reg: str) -> Path:
    return SKILLS / reg / "README.md"


def example_path(reg: str) -> Path:
    return SKILLS / reg / "examples/demo.md"


def _code_rows(reg: str) -> str:
    pairs = (
        ("__main__.py", "test_regcheck.py"),
        (f"rules/{reg.replace('-', '_')}.py", "test_rule_modules.py"),
        *EXTRA_CODE.get(reg, ()),
    )
    return "\n".join(f"| `{PACKAGE}/{module}` | `{PACKAGE}/{test}` |" for module, test in pairs)


def _evals(reg: str) -> str:
    names = sorted(p.name for p in (PLUGIN / "evals").glob(f"reg-{reg}-*") if p.is_dir())
    return "\n".join(f"- `{name}`" for name in names) or "None."


def render_readme(reg: str) -> str:
    rules = REGISTRY[reg]
    checked = sum(1 for r in rules if r.check)
    return Template(README_TEMPLATE.read_text(encoding="utf-8")).substitute(
        reg=reg,
        title=META[reg].title,
        count=len(rules),
        n_code=checked,
        n_review=len(rules) - checked,
        code=_code_rows(reg),
        evals=_evals(reg),
    )


def demo_run(reg: str) -> tuple[int, str]:
    done = subprocess.run(
        [sys.executable, "-m", "devkit_regcheck", "--root", str(DEMO), "--reg", reg, "--app", DEMO_APP],
        capture_output=True,
        text=True,
        timeout=TIMEOUT_S,
        check=False,
        env={**os.environ, "PYTHONPATH": os.pathsep.join(p for p in sys.path if p)},
    )
    return done.returncode, done.stdout.rstrip("\n")


def render_example(reg: str) -> str:
    code, output = demo_run(reg)
    return Template(EXAMPLE_TEMPLATE.read_text(encoding="utf-8")).substitute(reg=reg, output=output, code=code)


def _differs(path: Path, text: str) -> bool:
    return not path.is_file() or path.read_text(encoding="utf-8") != text


def stale() -> list[str]:
    readmes = [f"{reg}/README.md" for reg in REGISTRY if _differs(readme_path(reg), render_readme(reg))]
    examples = [f"{reg}/examples/demo.md" for reg in REGISTRY if _differs(example_path(reg), render_example(reg))]
    return readmes + examples


def write() -> None:
    for reg in REGISTRY:
        readme_path(reg).write_text(render_readme(reg), encoding="utf-8")
        example_path(reg).parent.mkdir(exist_ok=True)
        example_path(reg).write_text(render_example(reg), encoding="utf-8")
