"""Shared edge for the gateway-guard hooks: read the event, load devkit.toml, answer in Claude Code's JSON.

A hook that fails blocks one time only, so Claude is never stuck. Messages name keys, never values.
"""

from __future__ import annotations

import json
import os
import re
import sys
import tempfile
import tomllib
from collections.abc import Iterable
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from route_hosts import route_hosts

ROOT_ENVS = ("GATEWAY_GUARD_ROOT", "CLAUDE_PROJECT_DIR")
CONFIG_NAME = "devkit.toml"
DEFAULT_ALLOWED_HOSTS = ("localhost", "127.0.0.1", "example.com", "example.se")
FILE_SUFFIXES = frozenset(
    {"py", "pyc", "md", "json", "jsonl", "toml", "yaml", "yml", "txt", "js", "ts", "sh"}
    | {"cfg", "ini", "lock", "csv", "log", "html", "css", "xml", "sql", "rs", "go"}
)
SLOT = re.compile(r"\$?\{[^{}]*\}")
URL = re.compile(r"https?://[^\s\"'<>)\]]+")
BARE_HOST = re.compile(
    r"(?<![\w./@:%\[\\^-])"
    r"((?:[a-z0-9][a-z0-9-]*\.)+[a-z]{2,}|\d{1,3}(?:\.\d{1,3}){3})"
    r"(?=:\d+(?:[/\s\"']|$)|/)",
    re.IGNORECASE,
)


class ConfigError(Exception):
    """A devkit.toml value has the wrong type or cannot be used. The text names the key, never the value."""


def project_root() -> Path:
    for name in ROOT_ENVS:
        if os.environ.get(name):
            return Path(os.environ[name]).resolve()
    return Path.cwd().resolve()


def read_event(stream: Any = None) -> dict[str, Any]:
    raw = (stream or sys.stdin).read()
    data = json.loads(raw) if raw.strip() else {}
    if not isinstance(data, dict):
        raise ValueError("event is not a JSON object")
    return data


def block(reason: str) -> str:
    return json.dumps({"decision": "block", "reason": reason})


def read_devkit(root: Path) -> dict[str, Any]:
    path = root / CONFIG_NAME
    if not path.is_file():
        return {}
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise ConfigError(f"{CONFIG_NAME} cannot be read ({type(exc).__name__})") from exc


def table(data: dict[str, Any], name: str) -> dict[str, Any]:
    section = data.get(name, {})
    if not isinstance(section, dict):
        raise ConfigError(f"{CONFIG_NAME} [{name}] is not a table")
    return section


def _string_list(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) and item for item in value)


def load_config(root: Path) -> dict[str, Any]:
    """Return `allowed_hosts`, `gateway_factory` and `models` of [regcheck], with defaults."""
    section = table(read_devkit(root), "regcheck")
    config: dict[str, Any] = {
        "allowed_hosts": list(DEFAULT_ALLOWED_HOSTS),
        "gateway_factory": "",
        "models": "",
        **{key: section[key] for key in ("allowed_hosts", "gateway_factory", "models") if key in section},
    }
    if not _string_list(config["allowed_hosts"]):
        raise ConfigError(f"{CONFIG_NAME} [regcheck] key allowed_hosts is not a list of strings")
    for key in ("gateway_factory", "models"):
        if not isinstance(config[key], str):
            raise ConfigError(f"{CONFIG_NAME} [regcheck] key {key} is not a string")
    return config


def permitted_hosts(config: dict[str, Any], root: Path) -> frozenset[str]:
    """The allowed hosts plus the host of every route in the models file."""
    models = str(config["models"])
    routes = route_hosts(root / models) if models else ()
    return frozenset(host.lower() for host in (*config["allowed_hosts"], *routes))


def _templated(url: str) -> bool:
    """True when the whole host of a URL is template slots, such as `{HOST}` or `${HOST}`. Code cannot know it.

    A host with a slot and a fixed part, such as `api.{region}.host.net`, is not skipped.
    """
    host = urlparse(url).netloc.rsplit("@", 1)[-1].split(":", 1)[0]
    return bool(SLOT.search(host)) and not SLOT.sub("", host).strip(".-")


def off_allowlist(text: str, allowed: Iterable[str]) -> bool:
    """True when a URL names a host that is not allowed. A URL whose host is a template slot is skipped."""
    permitted = {host.lower() for host in allowed}
    return any(urlparse(url).hostname not in permitted for url in URL.findall(text) if not _templated(url))


def _looks_like_file(host: str) -> bool:
    return host.rsplit(".", 1)[-1].lower() in FILE_SUFFIXES


def bare_host_off_allowlist(text: str, allowed: Iterable[str]) -> bool:
    """True when a scheme-less host (dotted name or IPv4, then `/` or `:port`) is not allowed."""
    permitted = {host.lower() for host in allowed}
    found = BARE_HOST.findall(URL.sub(" ", text))
    return any(host.lower() not in permitted and not _looks_like_file(host) for host in found)


def error_marker(state_env: str, state_name: str) -> Path:
    return Path(os.environ.get(state_env) or tempfile.gettempdir()) / state_name


def block_once(marker: Path, message: str) -> str:
    if marker.exists():
        return ""
    try:
        marker.touch()
    except OSError:
        return ""
    return block(message)


def fail_closed_once(marker: Path, hook_name: str, exc: Exception, retry: str) -> str:
    if isinstance(exc, ConfigError):
        return block_once(marker, f"{hook_name} blocks once: {exc}. Fix {CONFIG_NAME}.")
    return block_once(marker, f"{hook_name} could not run ({type(exc).__name__}). {retry}")
