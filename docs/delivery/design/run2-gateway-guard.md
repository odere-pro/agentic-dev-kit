---
description: "Design card: a new hooks-only plugin blocks a model call outside the gateway at write time and in Bash."
tags: [design, docs]
timestamp: 2026-12-08T05:25:40Z
---

# Design card: run 2, gateway-guard

Bottom line: a new hooks-only plugin blocks a model call outside the gateway at write time and in Bash. Stream folder: `plugins/gateway-guard`. Tasks run in order.

## Requirements

| ID | Must |
|---|---|
| GG-01 | Files: `.claude-plugin/plugin.json` (version 0.3.0, license MIT, author `odere-pro`), `README.md`, `hooks/hooks.json`, `scripts/` with `gateway_guard.py`, `command_guard.py`, `import_rules.py`, `route_hosts.py`, `hooklib.py` and their `*_test.py` |
| GG-02 | `hooks.json`: `PreToolUse` matcher `Write\|Edit\|MultiEdit` runs `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/gateway_guard.py"`. Matcher `Bash` runs `command_guard.py`. Timeout 10 s |
| GG-03 | Hooks use the standard library only and import only from this `scripts/` folder. The root is `GATEWAY_GUARD_ROOT`, else `CLAUDE_PROJECT_DIR`, else the current folder |
| GG-04 | The hooks read `devkit.toml` only. `[regcheck] allowed_hosts` defaults to the reg-check default. `gateway_factory` and `models` default to `""` |
| GG-05 | `[imports]` keys `provider_pattern`, `models_allowlist`, `http_client_pattern`, `http_call_pattern`, `http_client_exempt_paths` default to the case-study values (exempt: `[]`). No file or no table uses the defaults |
| GG-06 | A key of the wrong type or a regex that does not compile blocks one time only. The message names the key and `devkit.toml`, never a value |
| GG-07 | `route_hosts.py` reads the `routes:` block of the `[regcheck] models` file line by line and returns each `base_url` host. Block and flow mappings both work |
| GG-08 | The allowed hosts are `allowed_hosts` plus each route host. Each chain model uses a declared route, so each chain host passes. A host in no route and not on the list is blocked |
| GG-09 | `gateway_guard` blocks kinds `provider-import` (outside `gateway_factory`), `url-host-off-allowlist`, `http-client-outside-gateway` (outside the factory folder and the exempt paths) |
| GG-10 | Test files, Markdown, files outside the root and other tools pass. Each edit of a MultiEdit is scanned. The message holds kinds and the path, never the written text |
| GG-11 | `command_guard` blocks kinds `host-off-allowlist` and `provider-key-set`. A `sed` address such as `/\[tool.pytest/p`, a file name and a dotted module name are not hosts |
| GG-12 | On Python older than 3.11, `gateway_guard` and `command_guard` check the version before an import that needs 3.11. They block with the reason `python-too-old` and tell the owner to put Python 3.11+ first on `PATH` |

Reason for the route rules: a hook cannot parse full YAML with the standard library. reg-check GDPR-11 checks each chain route against `allowed_hosts`.

## Interfaces

- Input: one Claude Code hook event as JSON on stdin. Output: nothing (allow) or `{"decision": "block", "reason": ...}` on stdout, exit 0.
- Messages say "one model door" and name `devkit.toml`. They hold no project rule number.
- Sources (case study at `d916220`): `.claude/hooks/gateway_guard.py`, `command_guard.py`, `hooklib.py`, their `*_test.py`, and `scripts/import_rules.py`.
- Not copied: `.claude/hooks/tests/fixtures/verdict_*.json`. Only `verdict_schema_test.py` reads them, a reviewer check. Owner point.
- Tests feed JSON on stdin to a child `python3`. A test that imports a hook in process removes `hooklib` from `sys.modules` first and puts this `scripts/` first on `sys.path`. Each test has `@pytest.mark.req("GG-nn")`.
- Tests that read the case-study `settings.json` or a migration row are dropped. A test checks `hooks.json` instead.

## Acceptance

- `uv run pytest plugins/gateway-guard -q`
- `uv run pytest plugins/gateway-guard -q -k "route or chain"`
- `echo '{"tool_name":"Bash","tool_input":{"command":"ls"}}' | python3 plugins/gateway-guard/scripts/command_guard.py`
- `claude plugin validate plugins/gateway-guard`
- `! grep -rnE '^(import|from) (yaml|pydantic|devkit_)' plugins/gateway-guard/scripts`

## Integrate step adds

- `marketplace.json`: entry `gateway-guard`, version 0.3.0, source `./plugins/gateway-guard`.
- `pyproject.toml` mypy: the `hooklib` clash rule of the work-log card covers this plugin too.
- `docs/migration.md`: rows `gateway_guard`, `command_guard` and `import_rules` move to gateway-guard.
- `devkit.toml`: no key for this repo. `pyproject.toml` packages and `Makefile`: no change.
