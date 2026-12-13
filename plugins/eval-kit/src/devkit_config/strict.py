from __future__ import annotations

import re
from collections.abc import Collection
from typing import Any

MISSING: Any = object()
Path = tuple[str | int, ...]

TYPE_NAMES = {str: "a valid string", int: "a valid integer", bool: "a valid boolean", dict: "a valid dictionary"}


class SchemaError(ValueError):
    def __init__(self, path: Path, msg: str) -> None:
        self.path = path
        self.msg = msg
        super().__init__(f"{where(path)}: {msg}")


def where(path: Path) -> str:
    return ".".join(str(p) for p in path) or "-"


def require_map(data: object, path: Path = ()) -> dict[str, Any]:
    if not isinstance(data, dict) or not all(isinstance(k, str) for k in data):
        raise SchemaError(path, "Input should be a valid dictionary")
    return data


def _is(value: object, kind: type) -> bool:
    if kind is int:
        return isinstance(value, int) and not isinstance(value, bool)
    if kind is float:
        return isinstance(value, int | float) and not isinstance(value, bool)
    return isinstance(value, kind)


class Fields:
    def __init__(self, data: object, path: Path = (), *, allowed: Collection[str] | None = None) -> None:
        self.data = require_map(data, path)
        self.path = path
        if allowed is not None:
            unknown = sorted(set(self.data) - set(allowed))
            if unknown:
                raise SchemaError((*path, unknown[0]), "Extra inputs are not permitted")

    def at(self, key: str | int) -> Path:
        return (*self.path, key)

    def raw(self, key: str, default: Any = MISSING) -> Any:
        if key in self.data:
            return self.data[key]
        if default is MISSING:
            raise SchemaError(self.at(key), "Field required")
        return default

    def _typed(self, key: str, kind: type, default: Any) -> Any:
        value = self.raw(key, default)
        if value is None and default is None:
            return None
        if key in self.data and not _is(value, kind):
            name = "a valid number" if kind is float else TYPE_NAMES.get(kind, kind.__name__)
            raise SchemaError(self.at(key), f"Input should be {name}")
        return value

    def text(self, key: str, default: Any = MISSING, *, min_len: int = 0, pattern: str | None = None) -> Any:
        value = self._typed(key, str, default)
        if isinstance(value, str) and len(value) < min_len:
            raise SchemaError(self.at(key), f"String should have at least {min_len} character")
        if isinstance(value, str) and pattern is not None and not re.match(pattern, value):
            raise SchemaError(self.at(key), f"String should match pattern '{pattern}'")
        return value

    def choice(self, key: str, options: tuple[Any, ...], default: Any = MISSING) -> Any:
        value = self.raw(key, default)
        if not any(value == o and type(value) is type(o) for o in options):
            names = " or ".join(repr(o) for o in options)
            raise SchemaError(self.at(key), f"Input should be {names}")
        return value

    def flag(self, key: str, default: Any = MISSING) -> Any:
        return self._typed(key, bool, default)

    def integer(self, key: str, default: Any = MISSING, *, lo: int | None = None, hi: int | None = None) -> Any:
        value = self._typed(key, int, default)
        if value is not None:
            _bounds(self.at(key), value, lo, hi)
        return value

    def number(self, key: str, default: Any = MISSING) -> Any:
        value = self._typed(key, float, default)
        return None if value is None else float(value)

    def mapping(self, key: str, default: Any = MISSING) -> Any:
        return self._typed(key, dict, default)

    def texts(self, key: str, default: Any = MISSING, *, min_len: int = 0) -> Any:
        value = self.raw(key, default)
        if value is None and default is None:
            return None
        if not isinstance(value, list | tuple) or not all(isinstance(v, str) for v in value):
            raise SchemaError(self.at(key), "Input should be a valid list of strings")
        if len(value) < min_len:
            raise SchemaError(self.at(key), f"List should have at least {min_len} item")
        return tuple(value)


def _bounds(path: Path, value: int, lo: int | None, hi: int | None) -> None:
    if lo is not None and value < lo:
        raise SchemaError(path, f"Input should be greater than or equal to {lo}")
    if hi is not None and value > hi:
        raise SchemaError(path, f"Input should be less than or equal to {hi}")
