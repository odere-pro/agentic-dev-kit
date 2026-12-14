from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from devkit_lints.eval_graders import READ_ONLY_PROMPT
from devkit_lints.skill_lint import MAX_DESCRIPTION, plugins

NAME = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")
REQ = re.compile(r"^[A-Z][A-Z0-9]*-[A-Z0-9-]+$")
MODULE = re.compile(r"^devkit_[a-z0-9_]+(?:\.[a-z0-9_]+)*$")
FILE = re.compile(r"^[a-z0-9][a-z0-9-]*\.md$")
DEFAULT_FIXTURE = (("README.md", "# Sample project\n\nThis folder is a small project for the eval.\n"),)
HELP = frozenset({"-h", "--help"})
MAX_ARG = 100
ONE_LINE = re.compile(r"^[^\n\r$#\\]+$")
EVAL_KEYS = ("trigger", "behaviour", "expect", "judge", "negative", "negative_answer")


class SpecError(ValueError):
    def __init__(self, key: str, detail: str) -> None:
        super().__init__(f"spec: {key} {detail}")


@dataclass(frozen=True)
class Command:
    module: str
    args: tuple[str, ...]
    make_target: str
    help: str
    module_file: Path


@dataclass(frozen=True)
class Spec:
    plugin: str
    plugin_root: Path
    name: str
    req: str
    description: str
    summary: str
    does: str
    steps: tuple[str, ...]
    limits: tuple[str, ...]
    commands: tuple[Command, ...]
    reference: tuple[str, str, str]
    example: tuple[str, str]
    evals: dict[str, str]
    fixture: tuple[tuple[str, str], ...] = DEFAULT_FIXTURE

    @property
    def reads_only(self) -> bool:
        return READ_ONLY_PROMPT in self.evals["behaviour"]

    @property
    def skill_dir(self) -> Path:
        return self.plugin_root / "skills" / self.name


def _text(data: dict[str, Any], key: str, where: str = "") -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise SpecError(f"{where}{key}", "must be a text that is not empty")
    return value.strip()


def _texts(data: dict[str, Any], key: str) -> tuple[str, ...]:
    value = data.get(key)
    if not isinstance(value, list) or not value or not all(isinstance(v, str) and v.strip() for v in value):
        raise SpecError(key, "must be a list of one text or more")
    return tuple(v.strip() for v in value)


def _shaped(value: str, key: str, shape: re.Pattern[str]) -> str:
    if not shape.match(value):
        raise SpecError(key, f"'{value}' does not match {shape.pattern}")
    return value


def _module_file(src: Path, module: str) -> Path:
    path = src.joinpath(*module.split("."))
    return path / "__main__.py" if path.is_dir() else path.with_suffix(".py")


def _command(data: object, src: Path) -> Command:
    if not isinstance(data, dict):
        raise SpecError("commands", "must be a list of tables")
    module = _shaped(_text(data, "module", "commands."), "commands.module", MODULE)
    found = _module_file(src, module)
    if not found.is_file():
        raise SpecError("commands.module", f"{module} is not a module of this plugin")
    args = data.get("args", [])
    if not isinstance(args, list) or not all(isinstance(a, str) for a in args):
        raise SpecError("commands.args", "must be a list of texts")
    if any(len(a) > MAX_ARG for a in args):
        raise SpecError("commands.args", f"each argument has {MAX_ARG} characters or less")
    if HELP & set(args):
        raise SpecError("commands.args", "must not ask for help: the usage line names the interpreter")
    target = str(data.get("make_target", ""))
    if target:
        _shaped(target, "commands.make_target", NAME)
    helps = _shaped(_text(data, "help", "commands."), "commands.help", ONE_LINE) if target else ""
    return Command(module, tuple(args), target, helps, found)


def _evals(data: dict[str, Any]) -> dict[str, str]:
    table = data.get("evals")
    if not isinstance(table, dict):
        raise SpecError("evals", "must be a table")
    found = {key: _text(table, key, "evals.") for key in EVAL_KEYS}
    try:
        re.compile(found["expect"])
    except re.error as exc:
        raise SpecError("evals.expect", f"does not compile ({exc})") from None
    if re.search(r"\(\?[aiLmsux-]+[):]", found["expect"]):
        raise SpecError("evals.expect", "has an inline flag such as (?i): the grader engine is JavaScript")
    return found


def _pair(data: dict[str, Any], key: str, fields: tuple[str, ...]) -> tuple[str, ...]:
    table = data.get(key)
    if not isinstance(table, dict):
        raise SpecError(key, "must be a table")
    return tuple(_text(table, f, f"{key}.") for f in fields)


def _plugin_root(root: Path, name: str) -> Path:
    found = [p.root for p in plugins(root) if p.name == name]
    if not found:
        raise SpecError("plugin", f"'{name}' is not a plugin of the marketplace")
    return found[0]


def _description(data: dict[str, Any]) -> str:
    text = _text(data, "description")
    if "Use when" not in text or len(text) > MAX_DESCRIPTION:
        raise SpecError("description", f"needs 'Use when' and {MAX_DESCRIPTION} characters or less")
    return text


def _read(path: Path) -> dict[str, Any]:
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise SpecError("file", f"cannot read: {exc.strerror}") from None
    except tomllib.TOMLDecodeError as exc:
        raise SpecError("file", f"not valid TOML ({exc})") from None


def _fixture(data: dict[str, Any]) -> tuple[tuple[str, str], ...]:
    table = data.get("fixture")
    if table is None:
        return DEFAULT_FIXTURE
    if not isinstance(table, dict) or not table:
        raise SpecError("fixture", "must be a table of relative paths and texts")
    for rel, text in table.items():
        parts = Path(rel).parts
        hidden = any(part.startswith(".git") for part in parts)
        if Path(rel).is_absolute() or ".." in parts or hidden or not parts or not isinstance(text, str):
            raise SpecError("fixture", f"'{rel}' must be a relative path inside the case, with a text")
    return tuple(sorted(table.items()))


def _reference(data: dict[str, Any]) -> tuple[str, str, str]:
    file, title, text = _pair(data, "reference", ("file", "title", "text"))
    return _shaped(file, "reference.file", FILE), title, text


def load(path: Path, root: Path) -> Spec:
    data = _read(path)
    plugin = _text(data, "plugin")
    plugin_root = _plugin_root(root, plugin)
    raw = data.get("commands", [])
    commands = tuple(_command(c, plugin_root / "src") for c in (raw if isinstance(raw, list) else [raw]))
    targets = [c.make_target for c in commands if c.make_target]
    if len(targets) != len(set(targets)):
        raise SpecError("commands.make_target", "names one target twice")
    example = ("", "") if commands else _pair(data, "example", ("title", "text"))
    return Spec(
        plugin=plugin,
        plugin_root=plugin_root,
        name=_shaped(_text(data, "name"), "name", NAME),
        req=_shaped(_text(data, "req"), "req", REQ),
        description=_description(data),
        summary=_text(data, "summary"),
        does=_text(data, "does"),
        steps=_texts(data, "steps"),
        limits=_texts(data, "limits"),
        commands=commands,
        reference=_reference(data),
        example=(example[0], example[1]),
        evals=_evals(data),
        fixture=_fixture(data),
    )
