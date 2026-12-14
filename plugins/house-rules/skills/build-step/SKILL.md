---
name: build-step
description: "Build one requirement the test-first way: find its ID in the spec, write a failing test marked with the ID, make the smallest change that passes, then run verify. Use when asked to implement, add or fix a feature that has a requirement ID, or to work on one requirement of a spec."
allowed-tools: Read, Glob, Grep, Edit, Write, Bash(uv run python *), Bash(python3 *), Bash(PYTHONPATH=* python3 *), Bash(make *), Bash(git status*), Bash(git diff*), Skill
---

# build-step

Build one requirement. Test first. Make the smallest change. Prove the result with the `verify` skill.

## Steps

1. Find the requirement ID in the spec. Read its row and its "Done when" text. If no ID exists, stop and ask for one.
2. Write one outcome test. Mark it `@pytest.mark.req("<ID>")`. The test runs the entry point and asserts what a caller observes.
3. Run the test with the recorder: `uv run python -m pytest -p devkit_lints.red_green <test>`. It must fail for the reason that the requirement names. Then run `make red-green REQ=<ID> STAGE=red`. It prints the `RED` line.
4. Make the smallest change that passes the test. Touch no file that the requirement does not need.
5. If the change adds a feature folder, write its `AGENTS.md` and `TODO.md` now, and add its row to the feature map. Put each open item of the spec in `TODO.md`.
6. Run the test again with the recorder. It must pass. Then run `make red-green REQ=<ID>`. It prints the `RED` and `GREEN` lines. Exit 1 means that a test has no red then green pair. Fix the cause.
7. Add the failure outcomes that the requirement names: bad input, empty input, a tool that is down.
8. Run the `verify` skill. Report its output.

## Limits

- Never edit a test to make it pass. If the test is wrong, say why, fix the test in its own step, and show it fail first.
- Never build a second requirement in the same step.
- Keep each module at 300 lines or less and each function at complexity 10 or less.
- Use fakes in tests. No network, no `sleep`, no unseeded randomness.
- In plugin or hook code, use the Python standard library only. Do not add a package, a Node script or a shell hook. Read YAML with `devkit_config.yaml_subset` and check a schema with `devkit_config.strict`.
- Give each new module a test that imports it, or a test file with the name of the module.
- For plugin code, `python -m devkit_lints.lint_imports` is the check.

## Red and green record

Without `make`, run `uv run python -m devkit_lints.red_green_report --req <ID>`. Without `uv`, run `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m devkit_lints.red_green_report --req <ID>`. Add `--stage red` for step 3. Paste the lines. Never write them by hand. If the recorder cannot run, write "Record not run" in the report.

## Comments in code

Follow section 5 of the `working` house rule.

- Do not add comments or docstrings in code, in any language. A docstring is a comment. Names, types and tests explain the code.
- These stay: tool directives (`# type: ignore`, `# noqa`, `// eslint-disable-next-line`, `//go:build`), a shebang on line 1, encoding lines and licence headers.
- For each comment or docstring in the code that you touch, do one of these. Then delete the comment.
  1. If it names missing work of this task, do the work.
  2. If it explains why or how, move the text to the folder `AGENTS.md` or to an architecture decision record (ADR).
  3. If it names future work, add an item to the folder `TODO.md`: the item, why it is open, and an owner or a ticket.
- A framework can read text at runtime, for example a Model Context Protocol (MCP) tool description, an API endpoint description or CLI help. Put that text in an explicit `description=` argument, not in a docstring.
- For Python, `python -m devkit_lints.lint_code` is the check.
- A new feature folder gets its `AGENTS.md` and its `TODO.md` in the same change. A fact or an open item goes there, not into code. `python -m devkit_lints.lint_structure` is the check.

## Report

```text
build-step: <ID>
<the lines that `make red-green` printed>
verify: <result>
Left: <what is not done, or "nothing">
```
