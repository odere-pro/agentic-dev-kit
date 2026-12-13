from __future__ import annotations

from pathlib import Path

import pytest

from devkit_regcheck.models_file import ModelsError, load_models, parse_models

pytestmark = pytest.mark.req("SO-04")

GOOD = """\
routes:
  local: {base_url: "http://localhost:1/v1", provider: {zdr: true}, extra: 1}
models:
  local/a: {route: local, heritage: {open_weights: true}}
roles:
  extract:
    owner: lead
    chains:
      1: {models: [local/a]}
"""


def _write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "models.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def test_a_models_file_loads_with_number_chain_keys_and_unknown_keys(tmp_path: Path) -> None:
    cfg = load_models(_write(tmp_path, GOOD))
    assert cfg.routes["local"].provider.zdr is True
    assert cfg.models["local/a"].heritage.open_weights is True
    assert cfg.roles["extract"].chains["1"].models == ("local/a",)
    assert cfg.roles["extract"].primary == ""


def test_an_empty_chain_names_its_path(tmp_path: Path) -> None:
    path = _write(tmp_path, "roles:\n  r:\n    chains:\n      '1': {models: []}\n")
    with pytest.raises(ModelsError, match=r"models.yaml: roles.r.chains.1.models: List should have at least 1 item"):
        load_models(path)


@pytest.mark.parametrize(
    ("text", "words"),
    [
        ("a: &x 1\n", "does not parse as YAML"),
        ("- a\n", "must be a mapping"),
        ("roles:\n  r: {chains: [1]}\n", "roles.r.chains: Input should be a valid dictionary"),
        ("routes:\n  x: {zdr: maybe}\n", "routes.x.zdr: Input should be a valid boolean"),
    ],
)
def test_bad_files_are_refused_with_the_cause(tmp_path: Path, text: str, words: str) -> None:
    with pytest.raises(ModelsError, match=words):
        load_models(_write(tmp_path, text))


def test_a_missing_file_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ModelsError, match="not found"):
        load_models(tmp_path / "nope.yaml")


def test_an_empty_mapping_gives_empty_tables() -> None:
    cfg = parse_models({})
    assert (cfg.routes, cfg.models, cfg.roles) == ({}, {}, {})
