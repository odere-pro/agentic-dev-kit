from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, TypeVar

from devkit_config.strict import Fields, SchemaError
from devkit_config.strict import Path as Where
from devkit_config.yaml_subset import YamlError
from devkit_config.yaml_subset import load as load_yaml

T = TypeVar("T")


class ModelsError(ValueError):
    pass


@dataclass(frozen=True)
class Heritage:
    open_weights: bool | None = None


@dataclass(frozen=True)
class Provider:
    zdr: bool | None = None


@dataclass(frozen=True)
class Route:
    base_url: str = ""
    data_class: str = ""
    zdr: bool | None = None
    provider: Provider = Provider()


@dataclass(frozen=True)
class Model:
    route: str = ""
    heritage: Heritage = Heritage()


@dataclass(frozen=True)
class Chain:
    models: tuple[str, ...]


@dataclass(frozen=True)
class Role:
    primary: str = ""
    owner: str = ""
    chains: dict[str, Chain] = field(default_factory=dict)


@dataclass(frozen=True)
class ModelsFile:
    routes: dict[str, Route] = field(default_factory=dict)
    models: dict[str, Model] = field(default_factory=dict)
    roles: dict[str, Role] = field(default_factory=dict)


def _route(data: object, path: Where) -> Route:
    f = Fields(data, path)
    provider = Fields(f.mapping("provider", {}), f.at("provider"))
    return Route(
        f.text("base_url", ""), f.text("data_class", ""), f.flag("zdr", None), Provider(provider.flag("zdr", None))
    )


def _model(data: object, path: Where) -> Model:
    f = Fields(data, path)
    heritage = Fields(f.mapping("heritage", {}), f.at("heritage"))
    return Model(f.text("route", ""), Heritage(heritage.flag("open_weights", None)))


def _role(data: object, path: Where) -> Role:
    f = Fields(data, path)
    raw = f.raw("chains", {})
    if not isinstance(raw, dict):
        raise SchemaError(f.at("chains"), "Input should be a valid dictionary")
    chains = {str(k): Chain(Fields(v, (*path, "chains", str(k))).texts("models", min_len=1)) for k, v in raw.items()}
    return Role(f.text("primary", ""), f.text("owner", ""), chains)


def _table(f: Fields, key: str, build: Callable[[object, Where], T]) -> dict[str, T]:
    return {name: build(value, (key, name)) for name, value in f.mapping(key, {}).items()}


def parse_models(data: object) -> ModelsFile:
    f = Fields(data)
    return ModelsFile(_table(f, "routes", _route), _table(f, "models", _model), _table(f, "roles", _role))


def load_models(path: Path) -> ModelsFile:
    if not path.is_file():
        raise ModelsError(f"models file not found: {path.name}")
    try:
        data: Any = load_yaml(path.read_text(encoding="utf-8"), source=path.name)
    except YamlError as exc:
        raise ModelsError(f"{path.name} does not parse as YAML: {exc}") from exc
    if not isinstance(data, dict):
        raise ModelsError(f"{path.name} must be a mapping")
    try:
        return parse_models(data)
    except SchemaError as exc:
        raise ModelsError(f"{path.name}: {exc}") from exc
