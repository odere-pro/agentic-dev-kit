from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from devkit_lints import eval_graders, eval_scaffolds, resolve_root, skill_evals
from devkit_lints.skill_forms import check_forms
from devkit_lints.skill_layout import CODE_HEADING, NO_CODE, check_layout
from devkit_lints.skill_lint import Plugin, check_skills, plugins

LINKS_HEADING = "## References and examples"
FORBIDS = re.compile(r"^\s*max:\s*0\s*$", re.M)
SKILL_PATH = re.compile(r"skills/[a-z0-9-]+/")


def _section(text: str, heading: str) -> str | None:
    lines = text.splitlines()
    if heading not in lines:
        return None
    rest = lines[lines.index(heading) + 1 :]
    end = next((i for i, line in enumerate(rest) if line.startswith("## ")), len(rest))
    return "\n".join(rest[:end])


def _names(grader: str, name: str) -> bool:
    return bool(re.search(rf"skill.*(?<![\w-]){re.escape(name)}[\"')|]", grader))


def case_gaps(plugin: Plugin, name: str) -> list[str]:
    every = skill_evals.cases(plugin)
    trigger = [
        c for c in every if skill_evals.TRIGGER in c.tags and any(skill_evals._requires(name, g) for g in c.graders)
    ]
    negative = [
        c
        for c in every
        if ("no-trigger" in c.tags and c.name == f"{name}-no-trigger")
        or any(_names(g, name) and FORBIDS.search(g) for g in c.graders)
    ]
    gaps = [] if trigger else ["S-01 no trigger case (tag trigger, a grader that loads the skill)"]
    return gaps + (
        [] if negative else ["S-02 no negative case (<skill>-no-trigger, or a grader that forbids the skill)"]
    )


def _tests(plugin: Plugin) -> list[str]:
    files = [p for p in plugin.root.rglob("test_*.py") if plugin.evals not in p.parents]
    return [p.read_text(encoding="utf-8") for p in files]


def _reads(text: str, name: str, example: str) -> bool:
    if f"{name}/examples/{example}" in text or (f"{name}/examples" in text and f'"{example}"' in text):
        return True
    named = re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", text) or not SKILL_PATH.search(text)
    return f'"examples/{example}"' in text and bool(named)


def _example_gaps(skill: Path, readme: str, tests: list[str]) -> list[str]:
    section = _section(readme, CODE_HEADING) or ""
    if NO_CODE in section:
        return []
    examples = sorted(p.name for p in (skill / "examples").glob("*.md"))
    return [f"S-03 no test reads examples/{e}" for e in examples if not any(_reads(t, skill.name, e) for t in tests)]


def link_gaps(skill: Path, readme: str) -> list[str]:
    section = _section(readme, LINKS_HEADING)
    if section is None:
        return [f"S-05 README.md has no heading '{LINKS_HEADING}'"]
    files = sorted(f"{d}/{p.name}" for d in ("references", "examples") for p in (skill / d).glob("*") if p.is_file())
    return [f"S-05 README.md does not link {rel}" for rel in files if f"]({rel})" not in section]


def _lint_problems(root: Path, plugin: Plugin, every: list[Plugin]) -> list[str]:
    return [
        *check_skills(root, plugin),
        *check_layout(plugin),
        *check_forms(plugin, every),
        *skill_evals.check(root, [plugin]),
    ]


def skill_gaps(root: Path, plugin: Plugin, every: list[Plugin], name: str) -> list[str]:
    skill = plugin.skills / name
    where = f"{plugin.name}:{name}: "
    gaps = [p.removeprefix(where) for p in _lint_problems(root, plugin, every) if p.startswith(where)]
    readme_path = skill / "README.md"
    readme = readme_path.read_text(encoding="utf-8") if readme_path.is_file() else ""
    gaps += case_gaps(plugin, name)
    gaps += _example_gaps(skill, readme, _tests(plugin))
    graders = eval_graders.check([plugin]) + eval_scaffolds.case_problems(plugin)
    gaps += [g.removeprefix(f"{plugin.name}:") for g in graders if g.startswith(f"{plugin.name}:{name}-")]
    return gaps + link_gaps(skill, readme)


def report(root: Path, only: str | None = None) -> tuple[list[str], int, int]:
    every = plugins(root)
    lines: list[str] = []
    total = ok = 0
    for plugin in every:
        for skill_md in sorted(plugin.skills.glob("*/SKILL.md")):
            key = f"{plugin.name}:{skill_md.parent.name}"
            if only and only != key:
                continue
            total += 1
            gaps = skill_gaps(root, plugin, every, skill_md.parent.name)
            ok += not gaps
            lines += [f"GAP {key}: {g}" for g in gaps] or [f"OK {key}"]
    return lines, ok, total


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Report each skill that is not at the skill standard of the marketplace.")
    ap.add_argument("--root", type=Path, default=None)
    ap.add_argument("--skill", default=None, help="plugin:name of one skill")
    args = ap.parse_args(argv)
    lines, ok, total = report(resolve_root(args.root), args.skill)
    if args.skill and total == 0:
        print(f"skill-standard: no skill {args.skill}", file=sys.stderr)
        return 2
    for line in lines:
        print(line)
    print(f"skill-standard: {ok} of {total} skills at the standard")
    return 0 if ok == total else 1


if __name__ == "__main__":
    sys.exit(main())
