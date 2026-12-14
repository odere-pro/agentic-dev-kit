from __future__ import annotations

import json
import re
from pathlib import Path
from string import Template

from devkit_lints.eval_graders import SHELL_WRITE
from devkit_lints.skill_lint import load_plugin
from devkit_lints.skill_spec import Spec

HERE = Path(__file__).parent
READ_TOOLS = ("Read", "Glob", "Grep", "Skill")


def _quote(text: str) -> str:
    return "'" + text.replace("'", "''") + "'"


def _skill_match(spec: Spec) -> str:
    return rf'"skill"\s*:\s*"(?:{re.escape(spec.plugin)}:)?{spec.name}"'


def _front(**keys: str) -> str:
    return "---\n" + "".join(f"{k}: {v}\n" for k, v in keys.items()) + "---\n"


def _grader(name: str, **keys: object) -> str:
    rows = [f"  - name: {_quote(name)}"]
    for key, value in keys.items():
        rows.append(f"    {key}: {_quote(value) if isinstance(value, str) else value}")
    return "\n".join(rows)


def _tools(spec: Spec) -> list[str]:
    tools = list(READ_TOOLS)
    tools += ["Bash"] if spec.commands else []
    tools += [] if spec.reads_only else ["Edit", "Write"]
    return tools


def _behaviour_graders(spec: Spec) -> str:
    graders = [_grader("skill-used", type="tool_used", tool="Skill", input_match=_skill_match(spec), min=1)]
    if spec.commands:
        names = [rf"-m\s+{re.escape(c.module)}(?![\w.])" for c in spec.commands]
        names += [rf"make\s+{c.make_target}\b" for c in spec.commands if c.make_target]
        runs = "|".join(dict.fromkeys(names))
        graders.append(_grader("runs-the-command", type="tool_used", tool="Bash", input_match=runs, min=1))
    graders.append(_grader("reports-the-result", type="regex", pattern=spec.evals["expect"]))
    if spec.reads_only and spec.commands:
        graders.append(_grader("no-shell-write", type="tool_used", tool="Bash", input_match=SHELL_WRITE, min=0, max=0))
    return "\n".join(graders)


def _makefile(spec: Spec) -> str:
    rows = [f"{c.make_target}:\n\tpython3 -m {c.module} $(ARGS)\n" for c in spec.commands if c.make_target]
    return json.dumps("".join(rows) or "all:\n\t@true\n")


def _indented(text: str) -> str:
    return "\n    ".join(text.splitlines())


def _behaviour(spec: Spec, case: str) -> dict[str, str]:
    files = {
        f"{case}/case.yaml": Template((HERE / "skill_case.yaml.tmpl").read_text(encoding="utf-8")).substitute(
            name=spec.name,
            tools=", ".join(_tools(spec)),
            prompt=_indented(spec.evals["behaviour"]),
            graders=_behaviour_graders(spec),
        ),
        f"{case}/scaffold.py": Template((HERE / "skill_scaffold.py.tmpl").read_text(encoding="utf-8")).substitute(
            makefile=_makefile(spec)
        ),
        f"{case}/graders/judge.md": _front(type="llm", weight="1") + "\n" + spec.evals["judge"] + "\n",
    }
    files.update({f"{case}/fixture/{rel}": text for rel, text in spec.fixture})
    return files


def _prompt(tags: str, text: str) -> str:
    return _front(max_turns="8", allowed_tools="[Read, Glob, Grep, Skill]", tags=tags, runs="1") + "\n" + text + "\n"


def _match(spec: Spec, low: int, high: int | None) -> str:
    keys = {"type": "tool_used", "tool": "Skill", "input_match": _quote(_skill_match(spec)), "min": str(low)}
    if high is not None:
        keys["max"] = str(high)
    return _front(**keys)


def evals_folder(spec: Spec) -> str:
    return load_plugin(spec.plugin_root).evals.relative_to(spec.plugin_root).as_posix()


def render_evals(spec: Spec) -> dict[str, str]:
    base = evals_folder(spec)
    trigger, behaviour, negative = (f"{base}/{spec.name}-{kind}" for kind in ("trigger", "behaviour", "no-trigger"))
    files = {
        f"{trigger}/prompt.md": _prompt("[trigger]", spec.evals["trigger"]),
        f"{trigger}/graders/used.md": _match(spec, 1, None),
        f"{negative}/prompt.md": _prompt("[no-trigger]", spec.evals["negative"]),
        f"{negative}/graders/not-used.md": _match(spec, 0, 0),
        f"{negative}/graders/answer.md": _front(type="llm", weight="1") + "\n" + spec.evals["negative_answer"] + "\n",
    }
    files.update(_behaviour(spec, behaviour))
    return files


def make_target(spec: Spec, held: str) -> str:
    rows = []
    for c in spec.commands:
        if c.make_target and not re.search(rf"^{re.escape(c.make_target)}:", held, re.M):
            rows.append(f"\n.PHONY: {c.make_target}\n{c.make_target}: ## {c.help}\n")
            rows.append(f"\t$(DEVKIT_PYTHON) -m {c.module} $(ARGS)\n")
    return "".join(rows)
