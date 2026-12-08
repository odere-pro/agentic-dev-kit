"""Provider-import and HTTP-client rules for the gateway guard (standard library only).

Reads [imports] from devkit.toml. Each key has a default, so no file or no table still works.
`provider_pattern` names provider SDK modules. `models_allowlist` names the generic
`pydantic_ai.models` names and submodules; any other name or submodule is provider-specific.
`http_client_pattern` names HTTP client modules, `http_call_pattern` names call shapes and
`http_client_exempt_paths` lists path prefixes exempt from the HTTP-client rule only.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from hooklib import CONFIG_NAME, ConfigError, read_devkit, table

SECTION = "imports"
LINE_START = r"^[ \t]*(?:from|import)[ \t]+"
DEFAULT_PROVIDER = (
    r"anthropic|openai|ollama|cohere|mistralai|groq|litellm|vertexai|google\.generativeai|google\.genai"
    r"|langchain_\w+|pydantic_ai\.providers"
)
DEFAULT_ALLOWLIST = ["Model", "fallback", "instrumented", "function", "test"]
DEFAULT_HTTP_CLIENT = r"httpx|requests|aiohttp|urllib3|urllib\.request|http\.client"
DEFAULT_HTTP_CALL = (
    r"\b(?:httpx|requests|urllib3)\.(?:get|post|put|patch|delete|head|request|Client|AsyncClient|Session)\("
    r"|\burlopen\(|\baiohttp\.ClientSession\("
)
MODELS_FROM = re.compile(
    r"^[ \t]*from[ \t]+pydantic_ai\.models(?:\.(\w+))?[ \t]*(?:import[ \t]*(\([^)]*\)|[^\n]*))?", re.M
)
MODELS_IMPORT = re.compile(r"^[ \t]*import[ \t]+pydantic_ai\.models\.(\w+)", re.M)


class ImportRulesError(ConfigError):
    """devkit.toml [imports] has a key of the wrong type or a regex that does not compile."""


@dataclass(frozen=True)
class ImportRules:
    provider: re.Pattern[str]
    allowlist: frozenset[str]
    http_import: re.Pattern[str]
    http_call: re.Pattern[str]

    def has_http_client(self, text: str) -> bool:
        return bool(self.http_import.search(text) or self.http_call.search(text))

    def has_provider_import(self, text: str) -> bool:
        return bool(self.provider.search(text)) or self._models_import_is_provider(text)

    def _models_import_is_provider(self, text: str) -> bool:
        if any(m.group(1) not in self.allowlist for m in MODELS_IMPORT.finditer(text)):
            return True
        return any(self._from_models_is_provider(m) for m in MODELS_FROM.finditer(text))

    def _from_models_is_provider(self, match: re.Match[str]) -> bool:
        submodule, imported = match.group(1), match.group(2)
        if submodule is not None:
            return submodule not in self.allowlist
        if imported is None:
            return False
        names = [part.split(" as ")[0].strip(" \t\r\n\\()") for part in re.sub(r"#[^\n]*", "", imported).split(",")]
        names = [name for name in names if name]
        return not names or any(name not in self.allowlist for name in names)


def _fail(key: str, problem: str) -> ImportRulesError:
    return ImportRulesError(f"{CONFIG_NAME} [{SECTION}] key {key} {problem}")


def _section(root: Path) -> dict[str, Any]:
    return table(read_devkit(root), SECTION)


def _string(section: dict[str, Any], key: str, default: str) -> str:
    value = section.get(key, default)
    if not isinstance(value, str) or not value:
        raise _fail(key, "is not a non-empty string")
    return value


def _strings(section: dict[str, Any], key: str, default: list[str]) -> list[str]:
    value = section.get(key, default)
    if not isinstance(value, list) or not all(isinstance(item, str) and item for item in value):
        raise _fail(key, "is not a list of non-empty strings")
    return value


def _compile(key: str, source: str) -> re.Pattern[str]:
    try:
        return re.compile(source, re.M)
    except re.error as exc:
        raise _fail(key, "is not a valid regex") from exc


def load_import_rules(root: Path) -> ImportRules:
    section = _section(root)
    provider = _string(section, "provider_pattern", DEFAULT_PROVIDER)
    http_import = _string(section, "http_client_pattern", DEFAULT_HTTP_CLIENT)
    http_call = _string(section, "http_call_pattern", DEFAULT_HTTP_CALL)
    return ImportRules(
        provider=_compile("provider_pattern", f"{LINE_START}(?:{provider})\\b"),
        allowlist=frozenset(_strings(section, "models_allowlist", DEFAULT_ALLOWLIST)),
        http_import=_compile("http_client_pattern", f"{LINE_START}(?:{http_import})\\b"),
        http_call=_compile("http_call_pattern", http_call),
    )


def load_http_exempt_paths(root: Path) -> tuple[str, ...]:
    return tuple(_strings(_section(root), "http_client_exempt_paths", []))
