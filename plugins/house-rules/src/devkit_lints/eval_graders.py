from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from devkit_config.yaml_subset import load as load_yaml
from devkit_lints.skill_lint import Plugin, frontmatter, load_plugin

READ_ONLY_PROMPT = "Change no file"
INLINE_FLAG = re.compile(r"\(\?[aiLmsux-]+[):]")
PATTERN_KEYS = ("pattern", "input_match")
SHELL_WRITE = (
    r'\bsed\s+(?:-[^\s"]*\s+)*-[a-zA-Z]*i|\bperl\s+(?:-[^\s"]*\s+)*-[a-zA-Z]*i|\|\s*tee\b'
    r'|(?<![-=0-9&>])>>?\s*(?!&|/dev/null|/tmp/|\$\{?TMPDIR)[^\s;&|"]'
    r'|(?:^|[\s;&|("])(?:mv|cp)\s[^;&|"]*\s(?!/dev/null|/tmp/|\$\{?TMPDIR)[^\s;&|"]+\s*(?:$|[;&|"])'
)
SHELL_WRITES = (
    "sed -i s/a/b/ app/src/a.py",
    "perl -pi -e s/a/b/ app/src/a.py",
    "echo row | tee app/docs/reg-review.md",
    "echo row > app/docs/reg-review.md",
    "echo row >> app/docs/reg-review.md",
    "mv app/new.yaml app/spec/regulations.yaml",
    "cp /tmp/x.md app/docs/reg-review.md",
)
READ_ONLY = (
    "uv run python -m devkit_regcheck review --app app 2>&1",
    "uv run python -m devkit_regcheck --reg gdpr --app app > /dev/null",
    "cat app/spec/regulations.yaml | head -40",
    "grep -rn consent app/src",
)


@dataclass(frozen=True)
class Case:
    name: str
    prompt: str
    tools: tuple[str, ...]
    graders: tuple[dict[str, Any], ...]


def _file_graders(folder: Path) -> list[dict[str, Any]]:
    return [{"name": g.stem, **frontmatter(g)} for g in sorted((folder / "graders").glob("*.md"))]


def _tools(value: object) -> tuple[str, ...]:
    return tuple(str(t) for t in value) if isinstance(value, list) else ()


def load_case(folder: Path) -> Case | None:
    yaml_file, prompt_file = folder / "case.yaml", folder / "prompt.md"
    if yaml_file.is_file():
        data = load_yaml(yaml_file.read_text(encoding="utf-8"), source=str(yaml_file))
        run = data.get("execution", {}) if isinstance(data, dict) else {}
        listed = data.get("graders", []) if isinstance(data, dict) else []
        graders = [g for g in listed if isinstance(g, dict)] + _file_graders(folder)
        return Case(folder.name, str(run.get("prompt", "")), _tools(run.get("allowed_tools")), tuple(graders))
    if prompt_file.is_file():
        text = prompt_file.read_text(encoding="utf-8")
        body = text.split("---", 2)[2] if text.startswith("---") else text
        tools = _tools(frontmatter(prompt_file).get("allowed_tools"))
        return Case(folder.name, body, tools, tuple(_file_graders(folder)))
    return None


def _never(case: Case) -> list[dict[str, Any]]:
    return [g for g in case.graders if g.get("type") == "tool_used" and g.get("max") == 0]


def _as_input(command: str) -> str:
    return json.dumps({"command": command})


def _shell_problems(case: Case) -> list[str]:
    if READ_ONLY_PROMPT not in case.prompt or "Bash" not in case.tools:
        return []
    patterns = [
        re.compile(str(g["input_match"])) for g in _never(case) if g.get("tool") == "Bash" and "input_match" in g
    ]
    if not patterns:
        return [f"GR-02 says '{READ_ONLY_PROMPT}' but has no Bash grader with max 0"]
    lets = [c for c in SHELL_WRITES if not any(p.search(_as_input(c)) for p in patterns)]
    blocks = [c for c in READ_ONLY if any(p.search(_as_input(c)) for p in patterns)]
    return [f"GR-02 the Bash grader lets '{c}' pass" for c in lets] + [
        f"GR-02 the Bash grader blocks the read '{c}'" for c in blocks
    ]


def _cannot_fail(grader: dict[str, Any]) -> bool:
    return grader.get("type") == "tool_used" and grader.get("min", 1) == 0 and "max" not in grader


def case_problems(case: Case) -> list[str]:
    found = [
        f"GR-01 grader '{g.get('name')}' forbids {g.get('tool')}, which the case does not allow"
        for g in _never(case)
        if g.get("tool") not in case.tools
    ]
    found += _shell_problems(case)
    found += [f"GR-03 grader '{g.get('name')}' cannot fail (min 0 and no max)" for g in case.graders if _cannot_fail(g)]
    found += [
        f"GR-04 grader '{g.get('name')}' has an inline flag: the grader engine is JavaScript, use the flags key"
        for g in case.graders
        if has_inline_flag(g)
    ]
    return found


def has_inline_flag(grader: dict[str, Any]) -> bool:
    return any(INLINE_FLAG.search(str(grader.get(key, ""))) for key in PATTERN_KEYS)


def cases(plugin: Plugin) -> list[Case]:
    found = (load_case(folder) for folder in sorted(plugin.evals.glob("*")) if folder.is_dir())
    return [c for c in found if c is not None]


def check(plugins: list[Plugin]) -> list[str]:
    return [f"{pl.name}:{c.name}: {p}" for pl in plugins for c in cases(pl) for p in case_problems(c)]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Grader rules of eval cases: graders that can fail, no shell writes.")
    ap.add_argument("--plugin", type=Path, action="append", required=True)
    args = ap.parse_args(argv)
    every = [load_plugin(p) for p in args.plugin]
    problems = check(every)
    for p in problems:
        print(p)
    print(f"eval-graders: {len(problems)} problems in {sum(len(cases(pl)) for pl in every)} cases")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
