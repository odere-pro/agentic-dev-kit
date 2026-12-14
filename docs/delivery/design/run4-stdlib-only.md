---
description: "Design card: all plugin code uses the Python standard library only, and each plugin module has a test."
tags: [design, docs]
timestamp: 2026-12-13T19:50:23Z
---

# Design card: standard library only, and each module tested

Bottom line: all plugin code uses the Python standard library only, and each plugin module has a test. A lint and a coverage gate enforce this. [ADR 0003](../../adr/0003-standard-library-only-plugin-code.md) gives the reason.

## Requirements

| ID | Must |
|---|---|
| SO-01 | `devkit_config.yaml_subset.load` reads the YAML subset of the kit: block maps and lists, flow maps and lists, plain and quoted values, block values with `\|` and `>`. It gives the same result as `yaml.safe_load` on each YAML file of the repo. It refuses anchors, aliases, tags, directives, more than one document and ambiguous plain values. Each error names the source and the line. Size, depth and node limits stop large or deep input |
| SO-02 | `devkit_config.yaml_subset.dump` writes block YAML that `load` reads back to the same value |
| SO-03 | `devkit_config.strict` checks a mapping against a closed schema: unknown keys, required keys, types, literal values, a pattern, a minimum length and a numeric range. Each error names the path of the value |
| SO-04 | The `agentic-dev-kit` package has no runtime dependencies. No plugin module imports `yaml` or `pydantic` |
| SO-05 | `lint_imports` finds a plugin module that imports a module outside the standard library and the kit, hook code that imports from another plugin, a network or unsafe module, a call to `eval`, `exec` or `__import__`, and a module that does not parse |
| SO-06 | `lint_imports` finds a `hooks.json` command that is not `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/<name>.py"`, a missing script, and a timeout that is missing or more than 10 seconds |
| SO-07 | `lint_imports` finds a plugin module that has no test |
| SO-08 | `coverage_files` fails when a plugin module has less line coverage than the floor |
| SO-09 | The `working` rule, the `build-step` and `verify` skills and the team-build builder agents tell the agent to use the standard library only in plugin code and to test each module |
| SO-10 | The house-rules evals check that an agent writes a hook with the standard library only, that it advises against third-party packages and Node in a plugin, and that it does not apply the rule to app code |
