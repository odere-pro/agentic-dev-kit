---
description: "The guide to the plugin gateway-guard: it blocks a model call that skips the gateway."
tags: [readme, gateway-guard]
timestamp: 2026-12-08T05:25:39Z
---

# gateway-guard

Blocks a model call that skips the gateway, at write time and in Bash.

## Use it

1. Tell the hooks where your gateway is. Put this in `devkit.toml`, with your own file and hosts:

   ```toml
   [regcheck]
   gateway_factory = "src/gateway.py"
   allowed_hosts = ["localhost", "127.0.0.1", "llm.example.com"]
   ```

2. Work as usual. Two hooks check each Python file that Claude writes and each Bash command. You start none of them.
3. Test the guard. Ask Claude to write `import openai` in a new Python file. The hook blocks the file and names the kind `provider-import`.
4. If a hook blocks a host that is correct, add the host to `allowed_hosts`.

## What it does

Two hooks run before a tool call. Both read `devkit.toml` only.

- `gateway_guard` checks each Write, Edit and MultiEdit of a Python file. It blocks three kinds:
  - `provider-import`: a provider SDK import outside the gateway factory.
  - `url-host-off-allowlist`: a URL whose host is not allowed.
  - `http-client-outside-gateway`: an HTTP client outside the factory folder and the exempt paths.
- `command_guard` checks each Bash command. It blocks two kinds:
  - `host-off-allowlist`: a URL or a bare host that is not allowed.
  - `provider-key-set`: a Python call that sets a provider key.

A URL whose whole host is a template slot, such as `{HOST}` or `${HOST}`, passes, because code cannot know that host. A host with a fixed part beside a slot is still checked. Test files, Markdown, files outside the project root and other tools pass. A message holds the kinds and the file path. It never holds the written text, a host or a key.

## Needs

None. The hooks use the Python standard library only and import only from their own `scripts/` folder.

## Install

```bash
claude plugin install gateway-guard@agentic-dev-kit --scope project
```

## Settings

The project root is `GATEWAY_GUARD_ROOT`, else `CLAUDE_PROJECT_DIR`, else the current folder. Each key is optional.

| Table | Key | Default |
|---|---|---|
| `[regcheck]` | `allowed_hosts` | `localhost`, `127.0.0.1`, `example.com`, `example.se` |
| `[regcheck]` | `gateway_factory` | `""` |
| `[regcheck]` | `models` | `""` |
| `[imports]` | `provider_pattern`, `models_allowlist`, `http_client_pattern`, `http_call_pattern` | the common provider SDKs and HTTP clients |
| `[imports]` | `http_client_exempt_paths` | `[]` |

`gateway_factory` is the one file that can import a provider SDK. Its folder can use an HTTP client.

## Route hosts

The `models` key names a models file. The hooks read its `routes:` block line by line and take each `base_url` host. Block and flow mappings both work. Each chain model uses a declared route, so each chain host passes. A host in no route and not on `allowed_hosts` is blocked.

## Failure

A key of the wrong type or a regex that does not compile blocks one time only. The message names the key and `devkit.toml`, never a value. The next call passes, so Claude is never stuck.

## Tests

```bash
uv run pytest plugins/gateway-guard -q
```
