"""route_hosts reads the routes block of a models file line by line."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from types import ModuleType

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hook_testkit import HOSTED_HOST, LOCAL_HOST, SCRIPTS, default_models, url


def _module() -> ModuleType:
    sys.path.insert(0, str(SCRIPTS))
    sys.modules.pop("hooklib", None)
    sys.modules.pop("route_hosts", None)
    return importlib.import_module("route_hosts")


@pytest.mark.req("GG-07")
def test_route_hosts_of_a_block_mapping(tmp_path: Path) -> None:
    models = tmp_path / "models.yaml"
    models.write_text(default_models(), encoding="utf-8")
    assert _module().route_hosts(models) == (LOCAL_HOST, HOSTED_HOST)


@pytest.mark.req("GG-07")
def test_route_hosts_of_a_flow_mapping(tmp_path: Path) -> None:
    models = tmp_path / "models.yaml"
    one, two, other = "one.example.org", "two.example.org", "no.example.org"
    models.write_text(
        f"routes:\n  a: {{ kind: x, base_url: '{url(one, ':8080/v1', 'http')}' }}\n"
        f'  b: {{ base_url: "{url(two)}", kind: y }}\n'
        f"models:\n  m:\n    base_url: {url(other)}\n",
        encoding="utf-8",
    )
    assert _module().route_hosts(models) == (one, two)


@pytest.mark.req("GG-07")
def test_route_hosts_stop_at_the_next_top_level_key_and_skip_comments(tmp_path: Path) -> None:
    models = tmp_path / "models.yaml"
    models.write_text(
        f"routes:\n  # base_url: {url('commented.example.org')}\n"
        f"  a:\n    base_url: {url('kept.example.org')}  # note\n"
        f"defaults:\n  base_url: {url('after.example.org')}\n",
        encoding="utf-8",
    )
    assert _module().route_hosts(models) == ("kept.example.org",)


@pytest.mark.req("GG-07")
def test_route_hosts_of_a_missing_file_or_block_is_empty(tmp_path: Path) -> None:
    module = _module()
    assert module.route_hosts(tmp_path / "absent.yaml") == ()
    plain = tmp_path / "plain.yaml"
    plain.write_text("models:\n  m:\n    route: a\n", encoding="utf-8")
    assert module.route_hosts(plain) == ()
