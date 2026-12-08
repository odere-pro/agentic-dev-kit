"""Which model, or which model chain, an eval run uses.

Chain N is the chain numbered N under `roles.<role>.chains` in `models.yaml`. A run-1 `pairs:` entry N reads as
chain N of 2 models. A route with `key_env` needs that variable set. The error names the variable, never a value.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import yaml

from devkit_evals.cases import EvalError

DEFAULT_TOTAL_S = 10.0


@dataclass(frozen=True)
class Selection:
    chain: int | None
    refs: tuple[str, ...]
    limits: tuple[float, ...] = ()
    total_s: float = DEFAULT_TOTAL_S


def _table(doc: Mapping[str, object], key: str, path: Path) -> Mapping[str, object]:
    value = doc.get(key)
    if not isinstance(value, Mapping):
        raise EvalError(f"{path}: `{key}` must be a mapping")
    return value


def _load(models: Path) -> Mapping[str, object]:
    try:
        doc = yaml.safe_load(models.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise EvalError(f"{models}: cannot read ({type(exc).__name__})") from exc
    if not isinstance(doc, Mapping):
        raise EvalError(f"{models}: must be a mapping")
    return doc


def _chain_selection(number: int, entry: object, models: Path) -> Selection:
    refs = entry.get("models") if isinstance(entry, Mapping) else None
    if not isinstance(refs, list) or not refs or not all(isinstance(r, str) for r in refs):
        raise EvalError(f"{models}: chain {number} needs a list of 1 or more models")
    limits = entry.get("switch_after_s", []) if isinstance(entry, Mapping) else []
    total = entry.get("total_s", DEFAULT_TOTAL_S) if isinstance(entry, Mapping) else DEFAULT_TOTAL_S
    numbers = (*limits, total) if isinstance(limits, list) else ()
    if not numbers or not all(isinstance(n, (int, float)) and not isinstance(n, bool) and n > 0 for n in numbers):
        raise EvalError(f"{models}: chain {number} needs positive switch_after_s and total_s")
    return Selection(number, tuple(refs), tuple(float(n) for n in limits), float(total))


def _role_chains(doc: Mapping[str, object], models: Path) -> dict[int, Selection]:
    found: dict[int, Selection] = {}
    roles = doc.get("roles")
    for role in roles.values() if isinstance(roles, Mapping) else ():
        chains = role.get("chains") if isinstance(role, Mapping) else None
        for key, entry in chains.items() if isinstance(chains, Mapping) else ():
            number = int(key) if str(key).isdigit() else 0
            if number < 1:
                raise EvalError(f"{models}: chain number {key} must be a whole number from 1")
            if number in found:
                raise EvalError(f"{models}: chain {number} appears more than once")
            found[number] = _chain_selection(number, entry, models)
    return found


def _pair_chains(doc: Mapping[str, object], models: Path) -> dict[int, Selection]:
    pairs = doc.get("pairs")
    found: dict[int, Selection] = {}
    for number, entry in enumerate(pairs if isinstance(pairs, list) else [], start=1):
        default = entry.get("default") if isinstance(entry, Mapping) else None
        fallback = entry.get("fallback") if isinstance(entry, Mapping) else None
        if not isinstance(default, str) or not isinstance(fallback, str):
            raise EvalError(f"{models}: pair {number} needs a default and a fallback")
        found[number] = Selection(number, (default, fallback))
    return found


def _chains(doc: Mapping[str, object], models: Path) -> dict[int, Selection]:
    from_roles, from_pairs = _role_chains(doc, models), _pair_chains(doc, models)
    if from_roles and from_pairs:
        raise EvalError(f"{models}: the file holds `pairs` and chains; use one of them")
    return from_roles or from_pairs


def _pick_chain(doc: Mapping[str, object], number: int, models: Path) -> Selection:
    chains = _chains(doc, models)
    if number not in chains:
        listed = ", ".join(str(n) for n in sorted(chains)) or "none"
        raise EvalError(f"{models}: chain {number} does not exist; the chain numbers that exist: {listed}")
    return chains[number]


def _key_env(doc: Mapping[str, object], ref: str, models: Path) -> str | None:
    table = _table(doc, "models", models)
    entry = table.get(ref)
    if not isinstance(entry, Mapping):
        raise EvalError(f"{models}: model {ref} is not listed")
    route = _table(doc, "routes", models).get(str(entry.get("route")))
    key = route.get("key_env") if isinstance(route, Mapping) else None
    return key if isinstance(key, str) else None


def _check_keys(doc: Mapping[str, object], selection: Selection, models: Path, environ: Mapping[str, str]) -> None:
    for ref in selection.refs:
        name = _key_env(doc, ref, models)
        if name and not environ.get(name, "").strip():
            raise EvalError(f"model {ref} needs the variable {name}, and it is empty")


def load_selection(
    models: Path | None, chain: int | None, model: str | None, environ: Mapping[str, str] | None = None
) -> Selection:
    """Pick one chain or one model. Both, or neither, is an error. Check that each selected route has its key."""
    if (chain is None) == (model is None):
        raise EvalError("give --chain or --model, not both and not neither")
    if models is None:
        if chain is not None:
            raise EvalError("--chain needs --models")
        return Selection(None, (str(model),))
    doc = _load(models)
    selection = _pick_chain(doc, chain, models) if chain is not None else Selection(None, (str(model),))
    _check_keys(doc, selection, models, os.environ if environ is None else environ)
    return selection
