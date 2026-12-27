---
description: "The goal, the hard rules, the commands and the map of this repo."
tags: [agents, root]
timestamp: 2026-12-08T00:26:40Z
---

# AGENTS.md: agentic-dev-kit

## Goal

This repo is a public Claude Code marketplace. It ships six plugins for work with AI coding agents and two agent teams:

- `pii-guard` stops personal data before it reaches the model.
- `reg-check` checks code against declared regulations.
- `house-rules` sets standing rules for work with AI and lints them. It also holds the slice check, the evidence page, test intent and mutation.
- `gateway-guard` blocks a model call that skips the gateway.
- `eval-kit` runs evals on one model or one model chain.
- `team-build` holds the delivery team, the role team and solo mode. The delivery team is the default.

## Hard rules

1. **General only.** Plugins hold no word from the project that first used them. `make lint-general` enforces this.
2. **Synthetic data only.** PII-shaped text lives only in test fixtures and synthetic data folders.
3. **Test first.** Each test asserts an outcome and carries `@pytest.mark.req("<ID>")`.
4. **Deterministic tests.** No network, sleep or unseeded randomness. `make lint-tests` enforces this.
5. **No comments and no docstrings in Python.** A fact goes to the folder `AGENTS.md`, an ADR or the folder `TODO.md`. `make lint-code` enforces this. Each package folder and each hook folder has an `AGENTS.md`, and each package folder has a `TODO.md`. `make lint-structure` enforces this.
6. **Small code.** A module has 300 lines or less. A function has complexity 10 or less. `make lint-size` enforces this for modules that are not tests.
7. **Simplified Technical English** in every Markdown file. `make lint-style` enforces this.
8. **Plugin code uses the standard library only, and each module has a test.** A hook is a `python3` script that imports only from its own plugin, and plugin code does not open the network. Plugin code holds no shell script and makes no shell call. `make lint-imports` and `make coverage-files` enforce this ([ADR 0003](docs/adr/0003-standard-library-only-plugin-code.md)). Each plugin keeps its own `hooklib.py`, and `make type-hooks` checks them one plugin at a time. The shared edge `hook_io.py` has its source in `house-rules`, and a plugin that uses it keeps a byte-equal copy ([ADR 0002](docs/adr/0002-one-hook-edge-copied-per-plugin.md)).
9. **Git.** Do not push or add a remote unless the owner asks. Commit only after `make check` is green. Add no AI attribution.
10. **Secrets.** Never read `.env` files. Keys reach code only through environment variables.
11. **Each plugin runs alone.** `PYTHONPATH=<plugin>/src python3 -m devkit_<package>` works when only that plugin folder exists. The source of `devkit_config` and `devkit_privacy` is in `pii-guard`. Each plugin that imports them keeps a byte-equal copy in its `src/`. `make lint-shared` enforces this ([ADR 0004](docs/adr/0004-each-plugin-runs-alone.md)).

## Commands

- `make setup`: install with uv.
- `make lint-shared`: each shared copy equals its source.
- `make test`: offline tests with a coverage gate and a CPU time budget. `TEST_CPU_BUDGET` limits the CPU seconds of all test processes, and `TEST_WALL_CEILING` stops a hang. The CPU time does not change much when the machine is busy. The target unsets `PYTHONDONTWRITEBYTECODE`. With that variable, a new worktree never gets a bytecode cache. Each child process then compiles `coverage` again, and a run costs about 35 s more CPU.
- `make lint-imports`: standard library only, `python3` hooks and a test for each plugin module.
- `make coverage-files`: 80% coverage or more for each plugin module, after `make test`.
- `make check`: the gate before every commit.
- `make lint-context`: the front matter, structure and context layer lints in one run of `python -m devkit_context check`.
- `make skills-render`: rewrite the regulation skills from the rule registry.
- `make skill-new SPEC=<file>`, `make skill-standard`: make a skill at the skill standard, and report each skill that is not. The project skill [`.claude/skills/skill-new`](.claude/skills/skill-new/README.md) tells the model how.
- `make slice-check`, `make evidence`, `make test-intent`: checks for one slice and one app.
- `make tag`: tag each plugin at its manifest version.
- `make site-install`, `make site-dev`, `make site-check`: install, start and check the site. Run `make site-check` after a change to `site/`, `marketplace.json`, a README or a front matter. It is not in `make check`, because it needs pnpm.

## Map

```text
.claude-plugin/   marketplace.json
plugins/          pii-guard, reg-check, house-rules, gateway-guard, eval-kit, team-build
                  (each: src or scripts, hooks, skills, evals)
docs/adr/         architecture decisions
site/             the site on GitHub Pages, an Astro app that reads the plugin files
devkit.toml       settings for this repo
```

## Context layers

Read the layers in order, and stop at the first file that answers. `uv run python -m devkit_context for <paths>` gives the files for one change.

| Layer | What | Where | When |
|---|---|---|---|
| L0 | The hard rules of this repo | `AGENTS.md` | Always, at the start of a task |
| L1 | The rules of the kit | `plugins/house-rules/rules` | Always. The session hook prints them |
| L2 | The rules of one folder | The `AGENTS.md` of each folder, such as `plugins/house-rules/src/devkit_context/AGENTS.md` | Before a change in that folder |
| L3 | The decisions and the designs | `docs/adr` and `docs/delivery/design` | Only when L0 to L2 do not answer |
| L4 | The skills | `plugins/house-rules/skills` and the skills of the other plugins | Only when a step needs the procedure |
