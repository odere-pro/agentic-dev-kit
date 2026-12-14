---
description: "Decision record: Plugin code uses the standard library only, and each module has a test."
tags: [adr, docs]
timestamp: 2026-12-13T19:50:23Z
---

# ADR 0003: Plugin code uses the standard library only, and each module has a test

**Status:** accepted, 2026-12-13. It replaces the dependency part of [ADR 0001](0001-plugins-with-one-python-package.md).

## Context

ADR 0001 keeps the hooks on the standard library, but the `src/` packages need `pyyaml` and `pydantic`. A project must install them before a lint or a check can run. Each package is code that this repo does not review, and each new release can change it. One test checks the import rule, and only for one plugin.

Some modules have no test. The total coverage gate does not show which module has no test.

## Options

1. Keep the two packages, and pin them with a lock file.
2. Remove the two packages. A small YAML reader and a small schema check in `devkit_config` do their work. A lint enforces the rule in each plugin.
3. Vendor the two packages into the repo.

## Decision

Option 2.

- `devkit_config.yaml_subset` reads and writes the YAML that the kit uses. It refuses anchors, aliases, tags and more than one document, so input cannot expand or make objects. A test compares it with `yaml.safe_load` on each YAML file of the repo.
- `devkit_config.strict` checks a mapping against a closed schema. Each error names the path of the value.
- `lint_imports` finds a plugin module that imports a module outside the standard library and the kit. It also finds a network or unsafe module and a hook that imports from another plugin. It finds a hook command that is not a `python3` script, and a module that has no test.
- `coverage_files` fails when one plugin module has less coverage than the floor.
- Test code can use test tools such as `pytest`. The dev group installs them. The lint skips test files.

## Consequences

- A project installs the kit with no other package. `python3` runs each hook and each check.
- A third-party release cannot change the behavior of the kit, and an attacker cannot use a dependency to get into the kit.
- The YAML reader supports a subset of YAML. A file outside the subset gets an error with the line and the cause. Put the value in quotes, or write it in a simpler form.
- A new module needs a test before `make check` passes.
