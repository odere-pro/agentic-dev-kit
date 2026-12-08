# AGENTS.md: agentic-dev-kit

## Goal

This repo is a public Claude Code marketplace. It ships three plugins for work with AI coding agents:

- `pii-guard` stops personal data before it reaches the model.
- `reg-check` checks code against declared regulations.
- `house-rules` sets standing rules for work with AI and lints them.

## Hard rules

1. **General only.** Plugins hold no word from the project that first used them. `make lint-general` enforces this.
2. **Synthetic data only.** PII-shaped text lives only in test fixtures and synthetic data folders.
3. **Test first.** Each test asserts an outcome and carries `@pytest.mark.req("<ID>")`.
4. **Deterministic tests.** No network, sleep or unseeded randomness. `make lint-tests` enforces this.
5. **No comments in Python.** Docstrings are allowed. `make lint-code` enforces this.
6. **Small code.** A module has 300 lines or less. A function has complexity 10 or less.
7. **Simplified Technical English** in every Markdown file. `make lint-style` enforces this.
8. **Hooks use the standard library only.** They import only from their own plugin.
9. **Git.** Do not push or add a remote unless the owner asks. Commit only after `make check` is green. Add no AI attribution.
10. **Secrets.** Never read `.env` files. Keys reach code only through environment variables.

## Commands

- `make setup`: install with uv.
- `make test`: offline tests with a coverage gate and a time budget.
- `make check`: the gate before every commit.
- `make skills-render`: rewrite the regulation skills from the rule registry.
- `make tag`: tag each plugin at its manifest version.

## Map

```text
.claude-plugin/   marketplace.json
plugins/          pii-guard, reg-check, house-rules (each: src, hooks, skills, evals)
docs/adr/         architecture decisions
devkit.toml       settings for this repo; devkit.toml replaces the old regkit.toml
```
