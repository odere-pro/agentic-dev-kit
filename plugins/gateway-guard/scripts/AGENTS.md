---
description: "Hooks of gateway-guard: block a model call that skips the gateway."
tags: [agents, scripts]
timestamp: 2026-12-12T12:00:00Z
---

# scripts

**Bottom line:** Two PreToolUse hooks block code and shell commands that go around the model gateway.

## Why

Claude Code runs these hooks with the plugin folder as the only import path. So each hook uses the standard library and its own plugin only. Each message names kinds and keys, never values.

## How

| File | What it holds |
|---|---|
| `gateway_guard.py` | PreToolUse on Write, Edit and MultiEdit. Scans the new text of a Python file outside tests. Reads `allowed_hosts`, `gateway_factory` and `models` from `[regcheck]` and the import keys from `[imports]` |
| `command_guard.py` | PreToolUse on Bash. Blocks a command that goes around the gateway or sets a provider key. The hosts of each model route pass |
| `import_rules.py` | The provider import and HTTP client rules from `[imports]`. Each key has a default |
| `route_hosts.py` | Reads each `base_url` of the `routes:` block of a models file line by line, without a YAML parser |
| `hooklib.py` | The shared edge: read the event, load `devkit.toml`, answer in Claude Code JSON |
| `hook_testkit.py`, `conftest.py` | Test helpers: a project root and a runner that sends JSON on stdin |

- **Fail mode:** a hook fails closed on an error, but never two times in a row, so Claude does not stop for good.
- **Old Python:** on Python older than 3.11, each guard blocks every call with `python-too-old`. The version check comes before the imports, because `hooklib.py` needs `tomllib`. Put Python 3.11+ first on `PATH`.
- **Tests:** `*_test.py` files run each hook as Claude Code does.
