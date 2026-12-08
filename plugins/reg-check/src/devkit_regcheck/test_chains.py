"""RC-21 to RC-23: chain rules read `roles.<role>.chains` and check every model of every chain."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import yaml

from devkit_regcheck.__main__ import check_app
from devkit_regcheck.config import Config
from devkit_regcheck.core import Finding

APP = "app"
OFF_LIST = "https://" + "other.test" + "/v1"
Edit = Callable[[dict[str, Any]], None]


def _of(root: Path, reg: str, rule: str) -> list[Finding]:
    return [f for f in check_app(Config.for_root(root), APP, reg) if f.rule == rule]


def _statuses(root: Path, reg: str, rule: str) -> list[str]:
    return [f.status for f in _of(root, reg, rule)]


def _change(root: Path, edit: Edit) -> None:
    path = root / "models.yaml"
    data = yaml.safe_load(path.read_text())
    edit(data)
    path.write_text(yaml.safe_dump(data, sort_keys=False))


def _chain(data: dict[str, Any], number: str = "1") -> dict[str, Any]:
    return data["roles"]["extract"]["chains"][number]  # type: ignore[no-any-return]


def _cloud_policy(**policy: object) -> Edit:
    def edit(data: dict[str, Any]) -> None:
        data["routes"]["cloud"]["provider"] = policy

    return edit


@pytest.mark.req("RC-22")
def test_chain_demo_with_three_models_passes_every_chain_rule(repo: Path) -> None:
    for reg, rule in (("gdpr", "GDPR-11"), ("gdpr", "GDPR-12"), ("iec-62304", "IEC62304-01")):
        assert _statuses(repo, reg, rule) == ["PASS"], rule


@pytest.mark.req("RC-22")
def test_chain_cloud_model_without_zdr_fails_with_its_position(repo: Path) -> None:
    _change(repo, _cloud_policy(zdr=False, data_collection="deny"))
    (found,) = _of(repo, "gdpr", "GDPR-11")
    assert found.status == "FAIL" and "chain 1 model 2" in found.detail and "zdr" in found.detail
    assert found.severity == "critical"


@pytest.mark.req("RC-22")
def test_chain_cloud_model_that_allows_data_collection_fails(repo: Path) -> None:
    _change(repo, _cloud_policy(zdr=True, data_collection="allow"))
    (found,) = _of(repo, "gdpr", "GDPR-11")
    assert found.status == "FAIL" and "data_collection" in found.detail


@pytest.mark.req("RC-22")
def test_chain_cloud_route_without_a_provider_block_fails(repo: Path) -> None:
    _change(repo, lambda data: data["routes"]["cloud"].pop("provider"))
    assert _statuses(repo, "gdpr", "GDPR-11") == ["FAIL"]


@pytest.mark.req("RC-22")
def test_chain_local_models_need_no_provider_policy(repo: Path) -> None:
    def edit(data: dict[str, Any]) -> None:
        data["routes"]["local"].pop("provider")
        _chain(data)["models"] = ["local/fake-a", "local/fake-c"]

    _change(repo, edit)
    assert _statuses(repo, "gdpr", "GDPR-11") == ["PASS"]


@pytest.mark.req("RC-22")
def test_chain_first_model_is_held_to_the_cloud_policy_too(repo: Path) -> None:
    def edit(data: dict[str, Any]) -> None:
        _chain(data)["models"] = ["cloud/fake-b", "local/fake-a"]
        data["routes"]["cloud"]["provider"] = {"zdr": False, "data_collection": "deny"}

    _change(repo, edit)
    (found,) = _of(repo, "gdpr", "GDPR-11")
    assert "chain 1 model 1" in found.detail


@pytest.mark.req("RC-22")
def test_chain_every_route_must_be_on_the_allowed_hosts(repo: Path) -> None:
    _change(repo, lambda data: data["routes"]["local"].update(base_url=OFF_LIST))
    found = [f for f in _of(repo, "gdpr", "GDPR-12") if f.status == "FAIL"]
    labels = sorted(f.detail.split(":")[0] for f in found)
    assert labels == ["chain 1 model 1", "chain 1 model 3"] and "other.test" in found[0].detail


@pytest.mark.req("RC-22")
def test_chain_third_model_with_a_latest_tag_fails_with_a_line(repo: Path) -> None:
    _change(repo, lambda data: data["models"]["local/fake-c"].update(id="llama3.2:latest"))
    (found,) = [f for f in _of(repo, "iec-62304", "IEC62304-01") if f.status == "FAIL"]
    assert found.detail.startswith("chain 1 model 3") and found.where.startswith("models.yaml:")
    assert int(found.where.split(":")[1]) > 1


@pytest.mark.req("RC-21")
def test_chain_findings_number_chains_across_roles(repo: Path) -> None:
    def edit(data: dict[str, Any]) -> None:
        data["models"]["ghost"] = {"route": "cloud", "id": "vendor/model:latest"}
        data["roles"]["judge"] = {"owner": "qa", "chains": {"2": {"models": ["local/fake-a", "ghost"]}}}

    _change(repo, edit)
    (found,) = [f for f in _of(repo, "iec-62304", "IEC62304-01") if f.status == "FAIL"]
    assert found.detail.startswith("chain 2 model 2")


@pytest.mark.req("RC-21")
def test_chain_naming_an_unknown_model_fails(repo: Path) -> None:
    _change(repo, lambda data: _chain(data)["models"].append("ghost"))
    found = [f for f in _of(repo, "gdpr", "GDPR-12") if f.status == "FAIL"]
    assert [f.detail.split(":")[0] for f in found] == ["chain 1 model 4"]


@pytest.mark.req("RC-21")
def test_chain_of_one_model_is_checked(repo: Path) -> None:
    _change(repo, lambda data: _chain(data).update(models=["cloud/fake-b"]))
    _change(repo, _cloud_policy(zdr=False))
    assert _statuses(repo, "gdpr", "GDPR-11") == ["FAIL"]


def _legacy(data: dict[str, Any]) -> None:
    data.pop("roles")
    data["pairs"] = [{"default": "local/fake-a", "fallback": "cloud/fake-b"}]


@pytest.mark.req("RC-23")
def test_pair_run1_entry_reads_as_chain_of_two_models(repo: Path) -> None:
    _change(repo, _legacy)
    assert _statuses(repo, "gdpr", "GDPR-11") == ["PASS"]
    _change(repo, _cloud_policy(zdr=False))
    (found,) = _of(repo, "gdpr", "GDPR-11")
    assert found.detail.startswith("chain 1 model 2")


@pytest.mark.req("RC-23")
def test_pair_together_with_chains_fails_with_a_line(repo: Path) -> None:
    _change(repo, lambda data: data.update(pairs=[{"default": "local/fake-a", "fallback": "cloud/fake-b"}]))
    (found,) = _of(repo, "gdpr", "GDPR-12")
    assert found.status == "FAIL" and "pairs" in found.detail and found.where.startswith("models.yaml:")


@pytest.mark.req("RC-23")
def test_chain_number_used_twice_fails_with_a_line(repo: Path) -> None:
    def edit(data: dict[str, Any]) -> None:
        data["roles"]["judge"] = {"owner": "qa", "chains": {"1": {"models": ["local/fake-a"]}}}

    _change(repo, edit)
    (found,) = _of(repo, "gdpr", "GDPR-12")
    assert found.status == "FAIL" and "chain 1" in found.detail and found.where.startswith("models.yaml:")


@pytest.mark.req("RC-23")
def test_chain_rules_skip_when_the_models_file_has_no_chain(repo: Path) -> None:
    _change(repo, lambda data: data.pop("roles"))
    for reg, rule in (("gdpr", "GDPR-11"), ("gdpr", "GDPR-12"), ("iec-62304", "IEC62304-01")):
        assert _statuses(repo, reg, rule) == ["SKIP"], rule


@pytest.mark.req("RC-23")
def test_chain_models_file_that_does_not_parse_fails(repo: Path) -> None:
    (repo / "models.yaml").write_text("roles: [oops\n")
    (found,) = _of(repo, "gdpr", "GDPR-12")
    assert found.status == "FAIL" and "models.yaml" in found.detail
