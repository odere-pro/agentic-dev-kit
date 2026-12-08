"""import_rules reads [imports] from devkit.toml, with defaults for each key."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from types import ModuleType

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hook_testkit import SCRIPTS


def _module() -> ModuleType:
    sys.path.insert(0, str(SCRIPTS))
    sys.modules.pop("hooklib", None)
    sys.modules.pop("import_rules", None)
    return importlib.import_module("import_rules")


def _root(tmp_path: Path, toml: str | None) -> Path:
    if toml is not None:
        (tmp_path / "devkit.toml").write_text(toml, encoding="utf-8")
    return tmp_path


@pytest.mark.req("GG-05")
@pytest.mark.parametrize("toml", [None, "", "[project]\napps = []\n", "[imports]\n"])
def test_no_file_or_no_table_uses_the_defaults(tmp_path: Path, toml: str | None) -> None:
    module = _module()
    root = _root(tmp_path, toml)
    rules = module.load_import_rules(root)
    assert rules.has_provider_import("import anthropic\n")
    assert not rules.has_provider_import("from pydantic_ai.models import Model\n")
    assert rules.has_http_client("import httpx\n")
    assert module.load_http_exempt_paths(root) == ()


@pytest.mark.req("GG-05")
def test_keys_of_the_table_replace_the_defaults(tmp_path: Path) -> None:
    module = _module()
    root = _root(
        tmp_path,
        '[imports]\nprovider_pattern = "vendor_sdk"\nhttp_client_exempt_paths = ["tools/"]\n',
    )
    rules = module.load_import_rules(root)
    assert rules.has_provider_import("import vendor_sdk\n")
    assert not rules.has_provider_import("import anthropic\n")
    assert module.load_http_exempt_paths(root) == ("tools/",)


@pytest.mark.req("GG-06")
@pytest.mark.parametrize(
    ("key", "line"),
    [
        ("provider_pattern", "provider_pattern = 5"),
        ("models_allowlist", 'models_allowlist = "Model"'),
        ("provider_pattern", 'provider_pattern = "("'),
        ("http_call_pattern", 'http_call_pattern = "["'),
        ("http_client_exempt_paths", 'http_client_exempt_paths = "scripts/"'),
    ],
)
def test_a_wrong_type_or_a_bad_regex_names_the_key_and_devkit_toml(tmp_path: Path, key: str, line: str) -> None:
    module = _module()
    root = _root(tmp_path, f"[imports]\n{line}\n")
    with pytest.raises(module.ImportRulesError) as caught:
        module.load_import_rules(root)
        module.load_http_exempt_paths(root)
    assert "devkit.toml" in str(caught.value) and key in str(caught.value)
    assert "Traceback" not in str(caught.value)
