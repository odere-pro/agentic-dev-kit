from __future__ import annotations

import json
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hook_testkit import HOSTED_HOST, LOCAL_HOST, ROGUE_HOST, default_models, reason_of, run_hook, url

PLANTED_IMPORT = "import " + "anthropic"
PLANTED_CALL = "requests." + "post(target)"
FACTORY = "app/gateway/factory.py"
APP_FILE = "app/service.py"
TOML = (
    f'[regcheck]\ngateway_factory = "{FACTORY}"\nmodels = "models.yaml"\nallowed_hosts = ["example.com"]\n'
    '[imports]\nhttp_client_exempt_paths = ["scripts/"]\n'
)
MakeRoot = Callable[..., Path]


def _write(root: Path, rel: str, content: str) -> dict[str, object]:
    return {"tool_name": "Write", "tool_input": {"file_path": str(root / rel), "content": content}}


def _run(event: object, root: Path, state: Path, raw: str | None = None, via: str = "GATEWAY_GUARD_ROOT") -> str:
    return run_hook("gateway_guard.py", event, root, state, raw, via)


@pytest.mark.req("GG-09")
def test_provider_import_outside_the_factory_blocks(make_root: MakeRoot, state: Path) -> None:
    root = make_root(TOML)
    assert "provider-import" in reason_of(_run(_write(root, APP_FILE, f"{PLANTED_IMPORT}\n"), root, state))


@pytest.mark.req("GG-09")
def test_provider_import_inside_the_factory_passes_and_its_folder_mate_blocks(make_root: MakeRoot, state: Path) -> None:
    root = make_root(TOML)
    assert _run(_write(root, FACTORY, f"{PLANTED_IMPORT}\n"), root, state) == ""
    mate = "app/gateway/__init__.py"
    assert "provider-import" in reason_of(_run(_write(root, mate, f"{PLANTED_IMPORT}\n"), root, state))


@pytest.mark.req("GG-09")
def test_url_host_off_the_allowlist_blocks(make_root: MakeRoot, state: Path) -> None:
    root = make_root(TOML)
    out = _run(_write(root, APP_FILE, f'URL = "{url(ROGUE_HOST)}"\n'), root, state)
    assert "url-host-off-allowlist" in reason_of(out)


@pytest.mark.req("GG-08")
def test_url_host_on_the_allowlist_passes(make_root: MakeRoot, state: Path) -> None:
    root = make_root(TOML)
    assert _run(_write(root, APP_FILE, f'URL = "{url("example.com")}"\n'), root, state) == ""


@pytest.mark.req("GG-08")
def test_route_host_passes_and_a_host_in_no_route_blocks(make_root: MakeRoot, state: Path) -> None:
    root = make_root(TOML, default_models())
    for host in (LOCAL_HOST, HOSTED_HOST):
        assert _run(_write(root, APP_FILE, f'URL = "{url(host)}"\n'), root, state) == ""
    out = _run(_write(root, APP_FILE, f'URL = "{url(ROGUE_HOST)}"\n'), root, state)
    assert "url-host-off-allowlist" in reason_of(out)


@pytest.mark.req("GG-08")
def test_every_chain_model_host_passes_through_its_declared_route(make_root: MakeRoot, state: Path) -> None:
    chain = "chains:\n  triage:\n    - local/model\n    - hosted/model\n"
    root = make_root(TOML, default_models() + chain)
    text = "".join(f'HOST_{i} = "{url(h)}"\n' for i, h in enumerate((LOCAL_HOST, HOSTED_HOST)))
    assert _run(_write(root, APP_FILE, text), root, state) == ""


@pytest.mark.req("GG-08")
def test_route_hosts_are_ignored_when_no_models_file_is_named(make_root: MakeRoot, state: Path) -> None:
    root = make_root('[regcheck]\nallowed_hosts = ["example.com"]\n', default_models())
    out = _run(_write(root, APP_FILE, f'URL = "{url(HOSTED_HOST)}"\n'), root, state)
    assert "url-host-off-allowlist" in reason_of(out)


@pytest.mark.req("GG-09")
def test_http_client_call_outside_the_gateway_blocks(make_root: MakeRoot, state: Path) -> None:
    root = make_root(TOML)
    edit = {"tool_name": "Edit", "tool_input": {"file_path": str(root / APP_FILE), "new_string": f"{PLANTED_CALL}\n"}}
    assert "http-client-outside-gateway" in reason_of(_run(edit, root, state))


@pytest.mark.req("GG-09")
@pytest.mark.parametrize(
    ("rel", "blocked"), [("app/gateway/client.py", False), ("scripts/probe.py", False), (APP_FILE, True)]
)
def test_http_client_import_passes_in_the_factory_folder_and_exempt_paths(
    make_root: MakeRoot, state: Path, rel: str, blocked: bool
) -> None:
    root = make_root(TOML)
    out = _run(_write(root, rel, "import " + "httpx\n"), root, state)
    assert ("http-client-outside-gateway" in reason_of(out)) if blocked else out == ""


@pytest.mark.req("GG-09")
@pytest.mark.parametrize("text", ["import " + "httpx2\n", "client = httpx2." + "AsyncClient(timeout=5)\n"])
@pytest.mark.parametrize(("rel", "blocked"), [(FACTORY, False), (APP_FILE, True)])
def test_httpx2_import_and_call_pass_in_the_factory_file_only(
    make_root: MakeRoot, state: Path, rel: str, blocked: bool, text: str
) -> None:
    root = make_root(TOML)
    out = _run(_write(root, rel, text), root, state)
    assert ("http-client-outside-gateway" in reason_of(out)) if blocked else out == ""


@pytest.mark.req("GG-09")
def test_the_exempt_path_keeps_the_provider_and_host_rules(make_root: MakeRoot, state: Path) -> None:
    root = make_root(TOML)
    assert "provider-import" in reason_of(_run(_write(root, "scripts/p.py", f"{PLANTED_IMPORT}\n"), root, state))
    out = _run(_write(root, "scripts/p.py", f'URL = "{url(ROGUE_HOST)}"\n'), root, state)
    assert "url-host-off-allowlist" in reason_of(out)


@pytest.mark.req("GG-10")
def test_each_edit_of_a_multi_edit_is_scanned(make_root: MakeRoot, state: Path) -> None:
    root = make_root(TOML)
    edits = [{"new_string": "x = 1\n"}, {"new_string": f"{PLANTED_IMPORT}\n"}]
    event = {"tool_name": "MultiEdit", "tool_input": {"file_path": str(root / APP_FILE), "edits": edits}}
    assert "provider-import" in reason_of(_run(event, root, state))


@pytest.mark.req("GG-10")
def test_the_message_holds_kinds_and_the_path_but_no_written_text(make_root: MakeRoot, state: Path) -> None:
    root = make_root(TOML)
    content = f'{PLANTED_IMPORT}\n{PLANTED_CALL}\nURL = "{url(ROGUE_HOST)}"\n'
    reason = reason_of(_run(_write(root, APP_FILE, content), root, state))
    assert "One model door" in reason and "devkit.toml" in reason and APP_FILE in reason
    for planted in ("anthropic", ROGUE_HOST, "requests", "target"):
        assert planted not in reason


@pytest.mark.req("GG-10")
@pytest.mark.parametrize("rel", ["app/test_planted.py", "app/planted_test.py", "docs/note.md"])
def test_test_files_and_markdown_pass(make_root: MakeRoot, state: Path, rel: str) -> None:
    root = make_root(TOML)
    text = f"{PLANTED_IMPORT}\n{url(ROGUE_HOST)}\n"
    assert _run(_write(root, rel, text), root, state) == ""


@pytest.mark.req("GG-10")
def test_a_path_outside_the_root_and_other_tools_pass(make_root: MakeRoot, state: Path) -> None:
    root = make_root(TOML)
    outside = {"tool_name": "Write", "tool_input": {"file_path": "/elsewhere/out.py", "content": PLANTED_IMPORT}}
    read = {"tool_name": "Read", "tool_input": {"file_path": str(root / APP_FILE)}}
    assert _run(outside, root, state) == ""
    assert _run(read, root, state) == ""


@pytest.mark.req("GG-03")
@pytest.mark.parametrize("via", ["GATEWAY_GUARD_ROOT", "CLAUDE_PROJECT_DIR", "cwd"])
def test_the_root_comes_from_the_env_variables_then_the_current_folder(
    make_root: MakeRoot, state: Path, via: str
) -> None:
    root = make_root(TOML)
    out = _run(_write(root, APP_FILE, f"{PLANTED_IMPORT}\n"), root, state, via=via)
    assert "provider-import" in reason_of(out)


@pytest.mark.req("GG-04")
def test_no_devkit_toml_uses_the_defaults_with_an_empty_factory(make_root: MakeRoot, state: Path) -> None:
    root = make_root(None)
    assert "provider-import" in reason_of(_run(_write(root, APP_FILE, f"{PLANTED_IMPORT}\n"), root, state))
    assert _run(_write(root, APP_FILE, f'URL = "{url("example.com")}"\n'), root, state) == ""


@pytest.mark.req("GG-05")
def test_the_import_keys_come_from_devkit_toml(make_root: MakeRoot, state: Path) -> None:
    root = make_root('[imports]\nprovider_pattern = "vendor_sdk"\n')
    assert _run(_write(root, APP_FILE, f"{PLANTED_IMPORT}\n"), root, state) == ""
    assert "provider-import" in reason_of(_run(_write(root, APP_FILE, "import vendor_sdk\n"), root, state))


@pytest.mark.req("GG-06")
@pytest.mark.parametrize(
    ("toml", "key"),
    [
        ('[imports]\nprovider_pattern = "("\n', "provider_pattern"),
        ('[imports]\nhttp_client_exempt_paths = "scripts/"\n', "http_client_exempt_paths"),
        ('[regcheck]\nallowed_hosts = "example.com"\n', "allowed_hosts"),
        ("[regcheck]\ngateway_factory = 3\n", "gateway_factory"),
    ],
)
def test_a_wrong_type_or_a_bad_regex_blocks_one_time_only_and_names_the_key(
    make_root: MakeRoot, state: Path, toml: str, key: str
) -> None:
    root = make_root(toml)
    event = _write(root, APP_FILE, "x = 1\n")
    reason = reason_of(_run(event, root, state))
    assert key in reason and "devkit.toml" in reason and "Traceback" not in reason
    assert _run(event, root, state) == ""


@pytest.mark.req("GG-06")
def test_a_value_of_a_bad_key_never_appears_in_the_message(make_root: MakeRoot, state: Path) -> None:
    root = make_root('[imports]\nprovider_pattern = "planted(value"\n')
    assert "planted" not in reason_of(_run(_write(root, APP_FILE, "x = 1\n"), root, state))


@pytest.mark.req("GG-06")
def test_a_hook_error_blocks_one_time_only(make_root: MakeRoot, state: Path) -> None:
    root = make_root(TOML)
    assert json.loads(_run(None, root, state, raw="[1]"))["decision"] == "block"
    assert _run(None, root, state, raw="[1]") == ""


@pytest.mark.req("GG-06")
def test_a_clean_call_after_an_error_is_judged_on_its_own(make_root: MakeRoot, state: Path) -> None:
    root = make_root(TOML)
    _run(None, root, state, raw="[1]")
    assert _run(_write(root, APP_FILE, "x = 1\n"), root, state) == ""
    assert "provider-import" in reason_of(_run(_write(root, APP_FILE, f"{PLANTED_IMPORT}\n"), root, state))
    assert json.loads(_run(None, root, state, raw="[1]"))["decision"] == "block"


IMPORT_CASES = [
    ("from pydantic_ai.models import Model\n", False),
    ("from pydantic_ai.models.function import FunctionModel\n", False),
    ("from pydantic_ai.models import (\n    Model,\n    fallback,\n)\n", False),
    ("from pydantic_ai.models.openai import OpenAIModel\n", True),
    ("import pydantic_ai.models.anthropic\n", True),
    ("from pydantic_ai.providers.openai import OpenAIProvider\n", True),
    ("from pydantic_ai.models.brandnew import Thing\n", True),
    ("from pydantic_ai.models import KnownModelName\n", True),
    ("from langchain_community import x\n", True),
    ("from langchain_openai import ChatOpenAI\n", True),
]


@pytest.mark.req("GG-05")
@pytest.mark.parametrize(("text", "blocked"), IMPORT_CASES)
def test_the_default_import_rule_decides_outside_the_factory(
    make_root: MakeRoot, state: Path, text: str, blocked: bool
) -> None:
    root = make_root(TOML)
    out = _run(_write(root, APP_FILE, text), root, state)
    assert ("provider-import" in reason_of(out)) if blocked else out == ""


SCHEME = "http" + "://"
TEMPLATES = [
    'f"' + SCHEME + '{HOST}:{port}/v1"',
    '"' + SCHEME + '{name}:*"',
    'f"' + SCHEME + '{cfg.host}/api"',
    '"' + SCHEME + '${HOST}:8080"',
]


@pytest.mark.req("GG-09")
@pytest.mark.parametrize("line", TEMPLATES)
def test_a_url_template_whose_host_is_a_placeholder_passes(make_root: MakeRoot, state: Path, line: str) -> None:
    root = make_root(TOML, default_models())
    assert _run(_write(root, APP_FILE, f"base = {line}\n"), root, state) == ""


@pytest.mark.req("GG-09")
@pytest.mark.parametrize("host", [ROGUE_HOST, "api.{region}." + ROGUE_HOST, ROGUE_HOST + "{suffix}"])
def test_a_template_with_a_fixed_host_part_off_the_allowlist_still_blocks(
    make_root: MakeRoot, state: Path, host: str
) -> None:
    root = make_root(TOML, default_models())
    content = 'base = f"' + url(host, "/{path}") + '"\n'
    assert "url-host-off-allowlist" in reason_of(_run(_write(root, APP_FILE, content), root, state))
