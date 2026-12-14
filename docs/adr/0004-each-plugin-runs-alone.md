---
description: "Decision record: Each plugin runs alone, with byte-equal copies of the shared packages."
tags: [adr, docs]
timestamp: 2026-12-13T22:21:48Z
---

# ADR 0004: Each plugin runs alone, with byte-equal copies of the shared packages

**Status:** accepted, 2026-12-13. It extends [ADR 0002](0002-one-hook-edge-copied-per-plugin.md) and [ADR 0003](0003-standard-library-only-plugin-code.md).

## Context

The Claude Code plugin cache holds each plugin in its own folder. A plugin cannot reach a sibling plugin by a stable path.

`reg-check`, `house-rules`, `eval-kit` and `work-log` import `devkit_config`. `reg-check`, `house-rules` and `work-log` also import `devkit_privacy`. Both packages lived only in `pii-guard`. So `PYTHONPATH=<plugin>/src python3 -m devkit_<package>` failed when only that plugin folder existed. `house-rules` and `eval-kit` did not declare a `pii-guard` dependency.

All code uses the standard library only (ADR 0003), so a copy needs no install step.

## Options

1. Byte-equal copies of the two packages in each plugin `src/`, with the same package names. A lint compares each copy with the source in `pii-guard`.
2. A private package name for the shared code in each plugin, such as `devkit_<package>/_shared/`, imported with relative imports. A lint keeps the copies equal.
3. A declared `pii-guard` dependency and a launcher that finds `pii-guard` in the cache.

## Spike

- Option 2 needs a new import path in about 50 files. It also breaks the docs and skill texts that name `devkit_config.yaml_subset` and `devkit_privacy.scan`, and `lint-links` checks those names. A test file in a copy cannot use a relative import, so a copy can hold no test of its own.
- Option 3 depends on a cache path that is not stable. It fails the goal when one plugin folder exists alone.
- Option 1 keeps each import and each name. A copy under the same name breaks three tools, and a small setting fixes each one:
  - mypy finds the same module twice. The `exclude` setting skips the copies, and the `mypy_path` order makes the source win.
  - pytest runs the copy tests against the source, because the source is first on `pythonpath`. `--ignore` skips the copies.
  - coverage lists a copy that no test loads as 0%. `omit` skips the copies.
- `lint_structure`, `lint_imports`, `lint_size`, `lint_code` and `lint_tests` pass on the copies with no change, because a copy holds its `AGENTS.md`, `TODO.md` and tests.

## Decision

Option 1.

- `plugins/pii-guard/src/devkit_config` and `plugins/pii-guard/src/devkit_privacy` are the source.
- `reg-check`, `house-rules` and `work-log` hold a copy of both folders. `eval-kit` holds a copy of `devkit_config`.
- `make lint-shared` (`devkit_lints.shared_copies`) fails when a copy has a missing, a changed or an extra file (SC-01 to SC-03). It also fails when a plugin imports a shared package and holds no copy (SC-04).
- `test_run_alone.py` copies one plugin folder to a temporary folder. It imports each module and runs `--help` of each command with `python -S` and `PYTHONPATH=<copy>/src`, so no installed package and no sibling plugin can help.
- The copy list is in `pyproject.toml` for pytest, mypy and coverage. A new copy needs a line in each of the three places.
- `pii-guard` keeps the source, so the plugin dependency `pii-guard` of `reg-check` and `work-log` stays a choice about the plugin set, not a code need.

## Consequences

- To change a shared module, edit the source in `pii-guard`, then copy the folder into each plugin that holds a copy. `make lint-shared` names each file that differs.
- A copy adds about 2 000 lines for each plugin. The tests of a copy do not run, so the cost in run time is small.
- Hook scripts still import only from their own plugin. This now holds for the shared packages as well.
- A new plugin that imports a shared package fails `make lint-shared` until it holds a copy.

## Note, 2026-12-13

The `work-log` plugin was removed on 2026-12-13. Git history keeps its code. The text above stays as the record of the decision.
