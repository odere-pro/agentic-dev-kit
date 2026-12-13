# Checks of this kit for each kind of change

These are the defaults of `devkit_lints.verify`. A project overrides them in the `[verify]` table of `devkit.toml`. Keys: `python`, `test`, `markdown`, `skill`, `data` (lists of commands) and `full` (one command).

| Kind (key) | Make target | What it runs |
|---|---|---|
| Python source | `make test`, `make lint`, `make type` | Tests with coverage, ruff, mypy |
| Python source | `make lint-code`, `make lint-size`, `make lint-imports` | Comments, module size, imports |
| A new folder | `make lint-structure` | Not a default. Add it to the `python` list when needed |
| Test files | `make lint-tests` | Determinism and requirement IDs |
| Markdown | `make lint-style`, `make lint-links` | Simplified Technical English and links |
| Skills, agents or eval cases | `make skills-lint` | Skill, agent and eval consistency |
| Data or fixtures | `make pii-scan`, `make secrets` | PII-shaped strings and secrets |
| Before a commit | `make check` | The full gate |
