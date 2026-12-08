# agentic-dev-kit

A Claude Code marketplace with three plugins for work with AI coding agents. Add the marketplace, then install the plugins you need.

## Plugins

| Plugin | What it does |
|---|---|
| `pii-guard` | Stops personal data before the model sees it. Reports counts and places, never values. |
| `reg-check` | One skill per regulation. Reports PASS, FAIL or REVIEW per rule, with file and line. |
| `house-rules` | Adds standing rules at session start. Lints check the mechanical part. |

## Install

```bash
claude plugin marketplace add odere-pro/agentic-dev-kit
claude plugin install pii-guard@agentic-dev-kit --scope project
claude plugin install reg-check@agentic-dev-kit --scope project
claude plugin install house-rules@agentic-dev-kit --scope project
```

## Settings

Put a `devkit.toml` in the project root. The tools read it. A missing file gives the defaults. The old name `regkit.toml` still works when `devkit.toml` is missing.

```toml
[project]
apps = []

[lints]
skip = ["evals", "fixtures"]
```

## Develop

```bash
make setup
make check
```

`make check` runs the lints, the type check, the tests and the plugin validation. Read [AGENTS.md](AGENTS.md) for the rules.

## Licence

MIT. See [LICENSE](LICENSE).
