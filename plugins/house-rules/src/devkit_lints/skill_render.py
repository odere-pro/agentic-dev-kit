from __future__ import annotations

import json
from pathlib import Path
from string import Template

from devkit_lints.skill_spec import Command, Spec

HERE = Path(__file__).parent
PLUGIN_FORM = "PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m"
BASE_TOOLS = ("Read", "Glob", "Grep")
WRITE_TOOLS = ("Edit", "Write")
NO_CODE = "No code. The model does each step."
LINE = 120


def _fill(template: str, **values: object) -> str:
    return Template((HERE / template).read_text(encoding="utf-8")).substitute(**values)


def _stem(module: str) -> str:
    parts = module.split(".")
    return parts[-1].replace("_", "-") if len(parts) > 1 else parts[0].replace("_", "-")


def example_paths(spec: Spec) -> list[tuple[str, Command]]:
    found: list[tuple[str, Command]] = []
    seen: set[str] = set()
    for command in spec.commands:
        stem, n = _stem(command.module), 2
        name = stem
        while name in seen:
            name, n = f"{stem}-{n}", n + 1
        seen.add(name)
        found.append((f"skills/{spec.name}/examples/{name}.md", command))
    return found


def example_test_path(spec: Spec) -> str:
    if not spec.commands:
        return ""
    folder = spec.commands[0].module_file.parent.relative_to(spec.plugin_root)
    return f"{folder.as_posix()}/test_skill_example_{spec.name.replace('-', '_')}.py"


def _shown(command: Command) -> str:
    return " ".join(("python3 -m", command.module, *command.args))


def _tools(spec: Spec) -> str:
    tools = list(BASE_TOOLS) + ([] if spec.reads_only else list(WRITE_TOOLS))
    for c in spec.commands:
        if c.make_target:
            tools.append(f"Bash(make {c.make_target}*)")
        tools += [f"Bash(uv run python -m {c.module}*)", f"Bash(PYTHONPATH=* python3 -m {c.module}*)"]
    return ", ".join(tools)


def _run_line(command: Command) -> str:
    uv = f"`uv run python -m {command.module}`"
    rest = f"Without `uv`, run `{PLUGIN_FORM} {command.module}`."
    if command.make_target:
        return f"- Run `make {command.make_target}` if the Makefile has it. Without it, run {uv}. {rest}"
    return f"- Run {uv}. {rest}"


def _commands(spec: Spec) -> str:
    if not spec.commands:
        return ""
    return "\n## Commands\n\n" + "\n".join(_run_line(c) for c in spec.commands) + "\n"


def _example_names(spec: Spec) -> list[str]:
    return [Path(rel).name for rel, _ in example_paths(spec)] or ["run.md"]


def _links(spec: Spec) -> str:
    ref = spec.reference
    rows = [f"- [references/{ref[0]}](references/{ref[0]}): {ref[1]}."]
    rows += [f"- [examples/{name}](examples/{name}): an example run." for name in _example_names(spec)]
    return "\n".join(rows)


def _bullets(items: tuple[str, ...]) -> str:
    return "\n".join(f"- {item}" for item in items)


def _quoted(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"')


def render_skill_md(spec: Spec) -> str:
    return _fill(
        "skill.md.tmpl",
        name=spec.name,
        description=_quoted(spec.description),
        tools=_tools(spec),
        summary=spec.summary,
        steps="\n".join(f"{n}. {step}" for n, step in enumerate(spec.steps, 1)),
        commands=_commands(spec),
        links=_links(spec),
        limits=_bullets(spec.limits),
    )


def _test_of(spec: Spec, command: Command) -> str:
    own = command.module_file.with_name(f"test_{command.module_file.stem}.py")
    return own.relative_to(spec.plugin_root).as_posix() if own.is_file() else example_test_path(spec)


def _code(spec: Spec) -> str:
    if not spec.commands:
        return "No code."
    rows = ["| Module | Test |", "|---|---|"]
    for c in spec.commands:
        rows.append(f"| `{c.module_file.relative_to(spec.plugin_root).as_posix()}` | `{_test_of(spec, c)}` |")
    return "\n".join(dict.fromkeys(rows))


def _readme_commands(spec: Spec) -> str:
    if not spec.commands:
        return NO_CODE
    lines = [" ".join(("uv run python -m", c.module, *c.args)) for c in spec.commands]
    return "```bash\n" + "\n".join(dict.fromkeys(lines)) + "\n```"


def case_names(spec: Spec) -> list[str]:
    return [f"{spec.name}-trigger", f"{spec.name}-behaviour", f"{spec.name}-no-trigger"]


def render_readme(spec: Spec) -> str:
    return _fill(
        "skill_readme.md.tmpl",
        name=spec.name,
        summary=spec.summary,
        does=spec.does,
        commands=_readme_commands(spec),
        code=_code(spec),
        evals="\n".join(f"- `{n}`" for n in case_names(spec)),
        links=_links(spec),
        limits=_bullets(spec.limits),
    )


def render_example(command: Command, run: tuple[int, str]) -> str:
    shown = _shown(command)
    return _fill("skill_example.md.tmpl", title=f"`{shown}`", command=shown, output=run[1], code=run[0])


def _py_tuple(items: tuple[str, ...]) -> str:
    inner = ", ".join(json.dumps(i) for i in items)
    return f"({inner},)" if len(items) == 1 else f"({inner})"


def _row(example: str, command: Command) -> str:
    args = _py_tuple(command.args)
    one = f"    ({json.dumps(example)}, {json.dumps(command.module)}, {args}),"
    if len(one) <= LINE:
        return one
    if len(f"        {args},") > LINE:
        args = "(\n" + "".join(f"            {json.dumps(a)},\n" for a in command.args) + "        )"
    return f"    (\n        {json.dumps(example)},\n        {json.dumps(command.module)},\n        {args},\n    ),"


def render_test(spec: Spec) -> str:
    rel = Path(example_test_path(spec))
    runs = "\n".join(_row(rel_ex, c) for rel_ex, c in example_paths(spec))
    return _fill("skill_example_test.py.tmpl", req=spec.req, depth=len(rel.parts) - 1, runs=runs)


def render_skill(spec: Spec, runs: dict[str, tuple[int, str]]) -> dict[str, str]:
    base = f"skills/{spec.name}"
    files = {
        f"{base}/SKILL.md": render_skill_md(spec),
        f"{base}/README.md": render_readme(spec),
        f"{base}/references/{spec.reference[0]}": f"# {spec.reference[1]}\n\n{spec.reference[2]}\n",
    }
    if not spec.commands:
        files[f"{base}/examples/run.md"] = f"# Example: {spec.example[0]}\n\n{spec.example[1]}\n"
        return files
    for rel, command in example_paths(spec):
        files[rel] = render_example(command, runs[rel])
    files[example_test_path(spec)] = render_test(spec)
    return files
