from __future__ import annotations

import json
import math

from devkit_config.yaml_scalar import YamlError, resolve

UNSAFE_START = frozenset("-?:,[]{}#&*!|>'\"%@` ")
YAML_BREAKS = {"\x85": "\\u0085", "\u2028": "\\u2028", "\u2029": "\\u2029"}


def dump(data: object) -> str:
    if _is_block(data):
        return "\n".join(_emit(data, 0)) + "\n"
    return _inline(data) + "\n"


def _is_block(value: object) -> bool:
    return isinstance(value, dict | list | tuple) and len(value) > 0


def _emit(value: object, ind: int) -> list[str]:
    if isinstance(value, dict):
        return _emit_map(value, ind)
    if isinstance(value, list | tuple):
        return _emit_seq(value, ind)
    raise YamlError(f"cannot write {type(value).__name__} as a YAML block")


def _emit_map(value: dict[object, object], ind: int) -> list[str]:
    pad = " " * ind
    out: list[str] = []
    for key, item in value.items():
        name = _inline(key)
        if isinstance(item, dict) and item:
            out += [f"{pad}{name}:", *_emit(item, ind + 2)]
        elif _is_block(item):
            out += [f"{pad}{name}:", *_emit(item, ind)]
        else:
            out.append(f"{pad}{name}: {_inline(item)}")
    return out


def _emit_seq(value: list[object] | tuple[object, ...], ind: int) -> list[str]:
    pad = " " * ind
    out: list[str] = []
    for item in value:
        if _is_block(item):
            sub = _emit(item, ind + 2)
            out += [f"{pad}- {sub[0][ind + 2 :]}", *sub[1:]]
        else:
            out.append(f"{pad}- {_inline(item)}")
    return out


def _inline(value: object) -> str:
    if isinstance(value, dict | list | tuple):
        if value:
            raise YamlError("a non-empty list or mapping cannot be written inline")
        return "{}" if isinstance(value, dict) else "[]"
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return _float(value)
    if isinstance(value, str):
        return value if _plain_safe(value) else _double_quoted(value)
    raise YamlError(f"cannot write {type(value).__name__} as YAML")


def _double_quoted(value: str) -> str:
    text = json.dumps(value, ensure_ascii=False)
    for char, escape in YAML_BREAKS.items():
        text = text.replace(char, escape)
    return text


def _float(value: float) -> str:
    if math.isnan(value):
        return ".nan"
    if math.isinf(value):
        return ".inf" if value > 0 else "-.inf"
    text = repr(value)
    return text.replace("e", ".0e") if "e" in text and "." not in text else text


def _plain_safe(text: str) -> bool:
    if not text or text != text.strip() or text[0] in UNSAFE_START:
        return False
    if any(ord(c) < 32 or c == "\x7f" or c in YAML_BREAKS for c in text):
        return False
    if ": " in text or " #" in text or text.endswith(":"):
        return False
    try:
        return resolve(text) == text
    except YamlError:
        return False
