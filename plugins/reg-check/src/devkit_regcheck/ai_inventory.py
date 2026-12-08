"""AI inventory: roles and chains in the models file, gateway call sites, and provider imports outside the factory.

Renders the page at `[regcheck] ai_inventory` from code. Exit 1 when a role has no owner, a chain names a model
that is not in `models`, `open_weights` is not set, a call site names an unknown role, app code imports a provider
outside `gateway_factory`, or the page differs from the render. Exit 2 when the models file is bad.
Prints places and counts, never source text. `--write` refreshes the page when no other finding exists.
"""

from __future__ import annotations

import argparse
import ast
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

import devkit_config
from devkit_regcheck.checks import PROVIDER_IMPORT, py_files
from devkit_regcheck.config import Config

LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})
UNKNOWN_ROLE = "?"
NO_CHAIN = "-"
JOIN = " > "


class _Table(BaseModel):
    model_config = ConfigDict(extra="ignore")


class Heritage(_Table):
    open_weights: bool | None = None


class Provider(_Table):
    zdr: bool | None = None


class Route(_Table):
    base_url: str = ""
    data_class: str = ""
    zdr: bool | None = None
    provider: Provider = Provider()


class Model(_Table):
    route: str = ""
    heritage: Heritage = Heritage()


class Chain(_Table):
    models: list[str] = Field(min_length=1)


class Role(_Table):
    primary: str = ""
    owner: str = ""
    chains: dict[str, Chain] = {}

    @field_validator("chains", mode="before")
    @classmethod
    def _number_keys(cls, value: Any) -> Any:
        return {str(k): v for k, v in value.items()} if isinstance(value, dict) else value


class ModelsFile(_Table):
    routes: dict[str, Route] = {}
    models: dict[str, Model] = {}
    roles: dict[str, Role] = {}


class ModelsError(ValueError):
    """The models file is missing, does not parse, or breaks the small schema."""


@dataclass(frozen=True)
class CallSite:
    path: str
    function: str
    role: str


@dataclass(frozen=True)
class Row:
    role: str
    chain: str
    refs: tuple[str, ...]
    owner: str


def load_models(path: Path) -> ModelsFile:
    if not path.is_file():
        raise ModelsError(f"models file not found: {path.name}")
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ModelsError(f"{path.name} does not parse as YAML: {type(exc).__name__}") from exc
    if not isinstance(data, dict):
        raise ModelsError(f"{path.name} must be a mapping")
    try:
        return ModelsFile.model_validate(data)
    except ValidationError as exc:
        where = "; ".join(".".join(str(p) for p in e["loc"]) + f": {e['msg']}" for e in exc.errors())
        raise ModelsError(f"{path.name}: {where}") from exc


def rows(cfg: ModelsFile) -> list[Row]:
    out = []
    for name, role in cfg.roles.items():
        if not role.chains:
            out.append(Row(name, NO_CHAIN, (role.primary,) if role.primary else (), role.owner))
        out += [Row(name, number, tuple(c.models), role.owner) for number, c in sorted(role.chains.items())]
    return out


def data_class(route: Route) -> str:
    if route.data_class:
        return route.data_class
    if (urlparse(route.base_url).hostname or "") in LOCAL_HOSTS:
        return "local"
    return "cloud zdr" if (route.zdr or route.provider.zdr) else "cloud"


def _weights(model: Model | None) -> str:
    value = model.heritage.open_weights if model else None
    return "?" if value is None else ("open" if value else "closed")


def _route_name(cfg: ModelsFile, ref: str) -> str:
    return cfg.models[ref].route if ref in cfg.models else "?"


def _cells(cfg: ModelsFile, row: Row) -> list[str]:
    routes = [_route_name(cfg, r) for r in row.refs]
    classes = [data_class(cfg.routes[n]) if n in cfg.routes else "?" for n in routes]
    weights = [_weights(cfg.models.get(r)) for r in row.refs]
    return [
        row.role,
        row.chain,
        JOIN.join(row.refs),
        JOIN.join(routes),
        JOIN.join(weights),
        JOIN.join(classes),
        row.owner,
    ]


def _string_constants(tree: ast.Module) -> dict[str, str]:
    found: dict[str, str] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            found.update({t.id: node.value.value for t in node.targets if isinstance(t, ast.Name)})
    return found


def _receiver_name(node: ast.expr) -> str:
    if isinstance(node, ast.Name):
        return node.id
    return node.attr if isinstance(node, ast.Attribute) else ""


def _is_call(node: ast.AST, receiver: str, method: str) -> bool:
    return (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == method
        and receiver in _receiver_name(node.func.value).lower()
    )


def _role_of(call: ast.Call, constants: dict[str, str]) -> str:
    first = call.args[0] if call.args else None
    if isinstance(first, ast.Constant) and isinstance(first.value, str):
        return first.value
    if isinstance(first, ast.Name):
        return constants.get(first.id, UNKNOWN_ROLE)
    return UNKNOWN_ROLE


def call_sites(source: str, rel: str, gateway_call: str) -> list[CallSite]:
    receiver, _, method = gateway_call.partition(".")
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    constants = _string_constants(tree)
    sites = []
    for scope in ast.walk(tree):
        if not isinstance(scope, ast.FunctionDef | ast.AsyncFunctionDef):
            continue
        inner = {
            id(n)
            for sub in ast.walk(scope)
            if sub is not scope and isinstance(sub, ast.FunctionDef | ast.AsyncFunctionDef)
            for n in ast.walk(sub)
        }
        sites += [
            CallSite(rel, scope.name, _role_of(n, constants))
            for n in ast.walk(scope)
            if isinstance(n, ast.Call) and _is_call(n, receiver.lower(), method) and id(n) not in inner
        ]
    return sorted(sites, key=lambda s: (s.path, s.function, s.role))


def scan_code(root: Path, cfg: Config) -> tuple[list[CallSite], list[str]]:
    bases = [*cfg.paths("code_dirs")]
    for app in devkit_config.apps(root):
        src = cfg.path("app_src", app)
        bases += [src] if src else []
    factory = cfg.path("gateway_factory")
    sites: list[CallSite] = []
    bypasses: list[str] = []
    for base in dict.fromkeys(bases):
        for path in sorted(py_files(base)):
            rel = path.relative_to(root).as_posix() if path.is_relative_to(root) else str(path)
            text = path.read_text(encoding="utf-8", errors="ignore")
            if path != factory and PROVIDER_IMPORT.search(text):
                bypasses.append(f"{rel}: provider import outside the gateway factory")
            sites += call_sites(text, rel, cfg.text("gateway_call"))
    return sorted(set(sites), key=lambda s: (s.path, s.function, s.role)), bypasses


def render(models: ModelsFile, sites: list[CallSite]) -> str:
    table = rows(models)
    lines = [
        "# AI inventory",
        "",
        f"**Bottom line:** the code has {len(table)} model chain(s) in {len(models.roles)} role(s) "
        f"and {len(sites)} gateway call site(s).",
        "",
        "Source: the models file and a scan of app code.",
        "Refresh with `python -m devkit_regcheck.ai_inventory --write`.",
        "",
        "## Chains",
        "",
        "| Role | Chain | Models | Routes | Weights | Data class | Owner |",
        "|---|---|---|---|---|---|---|",
        *[f"| {' | '.join(_cells(models, r))} |" for r in table],
        "",
        "Each owner is a role name, not a person.",
        "",
        "## Gateway call sites",
        "",
        "| File | Function | Role |",
        "|---|---|---|",
        *[f"| `{s.path}` | `{s.function}` | {s.role} |" for s in sites],
        "",
    ]
    return "\n".join(lines)


def findings(models: ModelsFile, sites: list[CallSite], bypasses: list[str]) -> list[str]:
    problems = [f"role {name}: no owner" for name, role in models.roles.items() if not role.owner]
    refs = dict.fromkeys(ref for r in rows(models) for ref in r.refs)
    problems += [f"model {ref}: not in models" for ref in refs if ref not in models.models]
    problems += [f"model {ref}: open_weights not set" for ref in refs if _weights(models.models.get(ref)) == "?"]
    problems += [f"{s.path}: call site in {s.function} names unknown role" for s in sites if s.role not in models.roles]
    return problems + bypasses


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=None)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args(argv)
    root = (args.root or devkit_config.project_root()).resolve()
    cfg = Config.for_root(root)
    path = cfg.path("models")
    try:
        if path is None:
            raise ModelsError("set [regcheck] models in devkit.toml")
        models = load_models(path)
    except ModelsError as exc:
        print(f"ai-inventory: {exc}")
        return 2
    sites, bypasses = scan_code(root, cfg)
    problems = findings(models, sites, bypasses)
    page = cfg.path("ai_inventory")
    if page is None:
        print("ai-inventory: set [regcheck] ai_inventory in devkit.toml")
        return 2
    expected = render(models, sites)
    if args.write and not problems:
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text(expected, encoding="utf-8")
    elif not page.is_file() or page.read_text(encoding="utf-8") != expected:
        problems.append(f"{cfg.text('ai_inventory')}: differs from the code; run with --write")
    print("\n".join(problems))
    print(f"ai-inventory: {len(rows(models))} chains, {len(sites)} call sites, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
