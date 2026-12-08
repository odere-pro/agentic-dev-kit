"""Model chains: read `roles.<role>.chains` in the models file and check every model of each chain.

Shape: `roles.<role>.chains."<n>": {models: [<ref>, ...]}`. A chain has 1 or more models and a unique number.
A run-1 `pairs: [{default: <ref>, fallback: <ref>}]` entry N reads as chain N of 2 models.
`models.<ref>` has `route` and `id`. `routes.<name>` has `base_url` and an optional `provider: {zdr, data_collection}`.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlparse

import yaml

from devkit_regcheck.core import Check, Ctx, Finding

LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})
LATEST = re.compile(r"(^|[:@/-])latest$", re.I)
PAIR_KEYS = ("default", "fallback")


@dataclass(frozen=True)
class Member:
    chain: int
    position: int
    ref: str
    model: dict[str, Any]
    route_name: str
    route: dict[str, Any]
    where: str

    @property
    def label(self) -> str:
        return f"chain {self.chain} model {self.position}"

    @property
    def host(self) -> str:
        return urlparse(str(self.route.get("base_url", ""))).hostname or ""

    @property
    def is_local(self) -> bool:
        return self.host in LOCAL_HOSTS


@dataclass(frozen=True)
class Setup:
    where: str = ""
    error: str = ""
    members: list[Member] = field(default_factory=list)


def _table(value: object) -> dict[str, Any]:
    return dict(value) if isinstance(value, dict) else {}


def _line(lines: list[str], name: str) -> int:
    pattern = re.compile(rf"""^\s*["']?{re.escape(name)}["']?\s*:""")
    return next((n for n, line in enumerate(lines, 1) if pattern.match(line)), 1)


def _chain_lists(data: dict[str, Any]) -> list[tuple[str, list[str]]]:
    """(number, refs) for each declared chain, in file order; run-1 pairs become chains of 2."""
    found: list[tuple[str, list[str]]] = []
    for role in _table(data.get("roles")).values():
        for number, chain in _table(_table(role).get("chains")).items():
            refs = _table(chain).get("models")
            found.append((str(number), [str(r) for r in refs] if isinstance(refs, list) else []))
    pairs = data.get("pairs")
    for index, pair in enumerate(pairs if isinstance(pairs, list) else [], 1):
        found.append((str(index), [str(_table(pair).get(key, "")) for key in PAIR_KEYS]))
    return found


def _members(data: dict[str, Any], lines: list[str], rel: str) -> Iterator[Member]:
    models, routes = _table(data.get("models")), _table(data.get("routes"))
    for number, refs in _chain_lists(data):
        for position, ref in enumerate(refs, 1):
            model = _table(models.get(ref))
            route_name = str(model.get("route", ""))
            where = f"{rel}:{_line(lines, ref) if ref in models else _line(lines, number)}"
            yield Member(int(number), position, ref, model, route_name, _table(routes.get(route_name)), where)


def _shape_error(data: dict[str, Any], lines: list[str], rel: str) -> Finding | None:
    numbers = [n for n, _ in _chain_lists(data)]
    has_chains = any(_table(_table(r).get("chains")) for r in _table(data.get("roles")).values())
    if data.get("pairs") and has_chains:
        return Finding("", "FAIL", "pairs: and chains in one file", f"{rel}:{_line(lines, 'pairs')}")
    for number in dict.fromkeys(numbers):
        if not number.isdigit():
            return Finding(
                "", "FAIL", f"chain {number}: the number must be a whole number", f"{rel}:{_line(lines, number)}"
            )
        if numbers.count(number) > 1:
            return Finding("", "FAIL", f"chain {number} is used twice", f"{rel}:{_line(lines, number)}")
    return None


def load(ctx: Ctx) -> Setup:
    """The chains of the models file. An empty `members` list means nothing to check."""
    path = ctx.cfg.path("models")
    if path is None or not path.is_file():
        return Setup()
    rel, text = ctx.rel(path), path.read_text(encoding="utf-8")
    try:
        data = _table(yaml.safe_load(text))
    except yaml.YAMLError:
        return Setup(rel, f"{path.name} does not parse as YAML")
    lines = text.splitlines()
    problem = _shape_error(data, lines, rel)
    if problem:
        return Setup(problem.where, problem.detail)
    return Setup(rel, members=list(_members(data, lines, rel)))


def over_members(rule: str, test: Callable[[Member], str]) -> Check:
    """FAIL once per member that `test` rejects; SKIP when the models file has no chain."""

    def check(ctx: Ctx) -> list[Finding]:
        setup = load(ctx)
        if setup.error:
            return [Finding(rule, "FAIL", setup.error, setup.where)]
        if not setup.members:
            return [Finding(rule, "SKIP", "no chain in the models file")]
        problems = ((m, test(m)) for m in setup.members)
        return [Finding(rule, "FAIL", f"{m.label}: {msg}", m.where) for m, msg in problems if msg]

    return check


def fixed_id(m: Member) -> str:
    model_id = str(m.model.get("id", ""))
    if not m.model:
        return f"model {m.ref or 'unnamed'} is not in models"
    if not model_id:
        return f"model {m.ref} has no id"
    return f"model {m.ref} id {model_id} is not a fixed tag" if LATEST.search(model_id) else ""


def retention_policy(m: Member) -> str:
    if m.is_local:
        return ""
    provider = _table(m.route.get("provider"))
    if provider.get("zdr") is not True:
        return f"route {m.route_name or 'unnamed'} needs provider zdr: true"
    if provider.get("data_collection") != "deny":
        return f"route {m.route_name} needs provider data_collection: deny"
    return ""


def on_allowlist(rule: str) -> Check:
    def check(ctx: Ctx) -> list[Finding]:
        hosts = ctx.cfg.hosts()

        def test(m: Member) -> str:
            if not m.host:
                return f"route {m.route_name or 'unnamed'} has no base_url host"
            return "" if m.host in hosts else f"host {m.host} is not on allowed_hosts"

        return over_members(rule, test)(ctx)

    return check
