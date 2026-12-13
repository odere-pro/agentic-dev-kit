from __future__ import annotations

import importlib
import io
import json
import sys
from pathlib import Path
from types import ModuleType

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hook_testkit import HOSTED_HOST, ROGUE_HOST, SCRIPTS, default_models, url


def _lib() -> ModuleType:
    sys.path.insert(0, str(SCRIPTS))
    sys.modules.pop("hooklib", None)
    sys.modules.pop("route_hosts", None)
    return importlib.import_module("hooklib")


def _root(tmp_path: Path, toml: str | None = None, models: str | None = None) -> Path:
    if toml is not None:
        (tmp_path / "devkit.toml").write_text(toml, encoding="utf-8")
    if models is not None:
        (tmp_path / "models.yaml").write_text(models, encoding="utf-8")
    return tmp_path


@pytest.mark.req("GG-03")
def test_project_root_prefers_the_gateway_guard_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    first, second = tmp_path / "first", tmp_path / "second"
    monkeypatch.setenv("GATEWAY_GUARD_ROOT", str(first))
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(second))
    assert _lib().project_root() == first.resolve()


@pytest.mark.req("GG-03")
def test_project_root_falls_back_to_the_current_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GATEWAY_GUARD_ROOT", raising=False)
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
    monkeypatch.chdir(tmp_path)
    assert _lib().project_root() == tmp_path.resolve()


@pytest.mark.req("GG-03")
def test_read_event_parses_an_object_and_treats_empty_input_as_empty() -> None:
    lib = _lib()
    assert lib.read_event(io.StringIO('{"tool_name": "Bash"}')) == {"tool_name": "Bash"}
    assert lib.read_event(io.StringIO("  \n")) == {}


@pytest.mark.req("GG-03")
def test_read_event_rejects_json_that_is_not_an_object() -> None:
    with pytest.raises(ValueError, match="not a JSON object"):
        _lib().read_event(io.StringIO("[1, 2]"))


@pytest.mark.req("GG-03")
def test_block_answers_in_claude_code_json() -> None:
    assert json.loads(_lib().block("why")) == {"decision": "block", "reason": "why"}


@pytest.mark.req("GG-04")
def test_load_config_uses_the_defaults_without_a_file(tmp_path: Path) -> None:
    lib = _lib()
    config = lib.load_config(_root(tmp_path))
    assert config == {"allowed_hosts": list(lib.DEFAULT_ALLOWED_HOSTS), "gateway_factory": "", "models": ""}


@pytest.mark.req("GG-04")
def test_load_config_reads_the_regcheck_keys(tmp_path: Path) -> None:
    toml = '[regcheck]\nallowed_hosts = ["example.com"]\ngateway_factory = "app/f.py"\nmodels = "models.yaml"\n'
    config = _lib().load_config(_root(tmp_path, toml))
    assert config == {"allowed_hosts": ["example.com"], "gateway_factory": "app/f.py", "models": "models.yaml"}


@pytest.mark.req("GG-06")
@pytest.mark.parametrize(
    ("toml", "named"),
    [
        ("regcheck = 1\n", "[regcheck] is not a table"),
        ('[regcheck]\nallowed_hosts = "example.com"\n', "allowed_hosts"),
        ('[regcheck]\nallowed_hosts = [""]\n', "allowed_hosts"),
        ("[regcheck]\ngateway_factory = 3\n", "gateway_factory"),
        ("[regcheck]\nmodels = false\n", "models"),
        ("[regcheck\n", "cannot be read (TOMLDecodeError)"),
    ],
)
def test_load_config_names_the_bad_key_and_the_file(tmp_path: Path, toml: str, named: str) -> None:
    lib = _lib()
    with pytest.raises(lib.ConfigError) as caught:
        lib.load_config(_root(tmp_path, toml))
    assert named in str(caught.value)
    assert "devkit.toml" in str(caught.value)


@pytest.mark.req("GG-08")
def test_permitted_hosts_join_the_allowlist_and_the_route_hosts(tmp_path: Path) -> None:
    lib = _lib()
    root = _root(tmp_path, models=default_models())
    config = {"allowed_hosts": ["Example.COM"], "gateway_factory": "", "models": "models.yaml"}
    assert lib.permitted_hosts(config, root) == frozenset({"example.com", "localhost", HOSTED_HOST})


@pytest.mark.req("GG-08")
def test_permitted_hosts_without_a_models_file_are_the_allowlist(tmp_path: Path) -> None:
    config = {"allowed_hosts": ["example.com"], "gateway_factory": "", "models": ""}
    assert _lib().permitted_hosts(config, tmp_path) == frozenset({"example.com"})


@pytest.mark.req("GG-09")
def test_off_allowlist_finds_a_url_host_not_on_the_list() -> None:
    lib = _lib()
    assert lib.off_allowlist(f'x = "{url(ROGUE_HOST)}"', ["example.com"]) is True
    assert lib.off_allowlist(f'x = "{url("EXAMPLE.com")}"', ["example.com"]) is False


@pytest.mark.req("GG-09")
def test_off_allowlist_skips_a_templated_host_only() -> None:
    lib = _lib()
    assert lib.off_allowlist('x = "https://${HOST}/v1"', []) is False
    assert lib.off_allowlist('x = "https://{name}.rogue-host.invalid/v1"', []) is True


@pytest.mark.req("GG-11")
def test_bare_host_off_allowlist_finds_a_host_with_a_port_or_a_path() -> None:
    lib = _lib()
    assert lib.bare_host_off_allowlist(f"curl {ROGUE_HOST}:8080/v1", []) is True
    assert lib.bare_host_off_allowlist(f"curl {ROGUE_HOST}/v1", [ROGUE_HOST]) is False


@pytest.mark.req("GG-11")
def test_bare_host_off_allowlist_skips_file_names_and_full_urls() -> None:
    lib = _lib()
    assert lib.bare_host_off_allowlist("cat notes.md:12 and setup.py/", []) is False
    assert lib.bare_host_off_allowlist(f"curl {url(ROGUE_HOST)}", []) is False


@pytest.mark.req("GG-06")
def test_error_marker_uses_the_state_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GG_TEST_STATE", str(tmp_path))
    assert _lib().error_marker("GG_TEST_STATE", "mark") == tmp_path / "mark"


@pytest.mark.req("GG-06")
def test_block_once_blocks_the_first_time_only(tmp_path: Path) -> None:
    lib = _lib()
    marker = tmp_path / "mark"
    assert json.loads(lib.block_once(marker, "stop"))["reason"] == "stop"
    assert lib.block_once(marker, "stop") == ""


@pytest.mark.req("GG-06")
def test_block_once_passes_when_the_marker_cannot_be_written(tmp_path: Path) -> None:
    assert _lib().block_once(tmp_path / "missing" / "mark", "stop") == ""


@pytest.mark.req("GG-06")
def test_fail_closed_once_names_the_config_file_for_a_config_error(tmp_path: Path) -> None:
    lib = _lib()
    out = lib.fail_closed_once(tmp_path / "a", "hook", lib.ConfigError("bad key"), "retry")
    assert json.loads(out)["reason"] == "hook blocks once: bad key. Fix devkit.toml."


@pytest.mark.req("GG-06")
def test_fail_closed_once_names_only_the_error_kind_for_other_errors(tmp_path: Path) -> None:
    out = _lib().fail_closed_once(tmp_path / "b", "hook", OSError("secret detail"), "Try again.")
    reason = json.loads(out)["reason"]
    assert reason == "hook could not run (OSError). Try again."
    assert "secret detail" not in reason
