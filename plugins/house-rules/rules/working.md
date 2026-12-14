# How to work (house rules)

These rules apply in every repo that enables the `house-rules` plugin. A project adds its own tools and paths in its `AGENTS.md`.

## 1. Code before model

Use the most deterministic tool that can do the job. Ask in this order:

| Order | Use | When | Example |
|---|---|---|---|
| 1 | Plain code (rules, regex, arithmetic, lookups, schemas) | The answer follows from data and rules | Dates and ages, min and max, PII masking, quote-in-text, counts, grouping by a key |
| 2 | Code around a model (schema, closed lists, validator, rules decide) | Language must be read, but code can check the result | Status per element with an exact quote; a label from a closed list |
| 3 | Model judgement | Nothing else works, and an eval measures it | Free text that a person reads; always marked as AI output |

- A number, date, dose, count or decision never comes from a model. Code computes it or checks it exactly.
- Before you add a model call, write one line in the plan: "Why code cannot do this." No line, no call.
- A model output is a proposal until code checks it: schema, enum, quote found, rules agree.

## 2. Test outcomes, not code

- A test asserts what a user or caller observes: the output contract, the CLI result, the alert, the audit line, the degraded result. Not private helpers or call counts.
- Each requirement has at least one **outcome test**. It runs the entry point end to end, with a fake model and a synthetic input file.
- Unit tests are welcome for hard logic. They do not replace the outcome test.
- Test the failure outcomes too: model down, timeout, bad JSON, PII in the input, injection text, empty input.
- Before you say that a test protects something, break the code once and watch the test fail.

## 3. Determinism

- Tests use fakes: a fake model, temp files, a fixed clock. No network, no real model, no `sleep`, no unseeded randomness. Real-model tests carry an opt-in marker.
- Model calls: `temperature: 0`, a pinned model and prompt version, a closed output schema. Run evals several times and report the spread. One run is not a result.
- A flaky test is a bug. Fix the cause. Do not retry it until it passes.
- Put PII-shaped test strings only in `tests/fixtures/`. Regcheck GDPR-02 fails on them anywhere else.
- `python -m devkit_lints.lint_tests` enforces the mechanical part of this section.

## 4. Evidence

- Paste the command and the tail of its output as evidence. Do not write "passed", "works" or "fixed" without it.
- If a tool fails, read its message and fix the cause. Do not switch tools to get around a check.
- A one-off command that you run twice becomes a `make` target or a script with a test.
- Use the project's check command before you say a task is done.

## 5. Comments in code

- Do not add comments or docstrings in code, in any language. A docstring is a comment. Names, types and tests explain the code.
- These stay: tool directives (`# type: ignore`, `# noqa`, `// eslint-disable-next-line`, `//go:build`), a shebang on line 1, encoding lines and licence headers.
- For each comment or docstring in the code that you touch, do one of these. Then delete the comment.
  1. If it names missing work of the current task, do the work.
  2. If it explains why or how, move the text to the folder `AGENTS.md` or to an architecture decision record (ADR).
  3. If it names future work, add an item to the folder `TODO.md`: the item, why it is open, and an owner or a ticket.
- A framework can read text at runtime, for example a Model Context Protocol (MCP) tool description, an API endpoint description or CLI help. Put that text in an explicit `description=` argument, not in a docstring.
- Change only the comments in the files of the task. Do not clean other files.
- For Python, `python -m devkit_lints.lint_code` is the check. For other languages, the reviewer checks the diff.

## 6. Feature folders

- Put each feature in its own folder under a feature root, such as `src/<feature>/`, with its tests.
- A new feature folder gets its `AGENTS.md` and its `TODO.md` in the same change. A fact goes to `AGENTS.md` and an open item goes to `TODO.md`, not into code.
- `AGENTS.md` has front matter (`description`, `tags`, `timestamp`), `# <folder>`, a `**Bottom line:**` line, `## Why` and `## How`.
- The front matter `timestamp` is the time of creation. An edit never changes it.
- `TODO.md` has front matter, `# TODO: <folder>`, the line `**Bottom line:** N open items. Remove an item when it is done.` and the table `| Item | Why it is open | Who decides |`. N is the count of rows.
- `python -m devkit_lints.lint_structure` is the check. `devkit.toml [structure]` names the feature roots.

## 7. Plugin and hook code: standard library only, each module tested

These rules apply to the code of a Claude Code plugin and to its hooks. They do not apply to the app code of a project.

- Use the Python standard library only. Do not add a third-party package, a Node script or a shell script to a plugin.
- Each hook runs as `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/<name>.py"` with a timeout of 10 seconds or less. A hook imports only from its own plugin.
- Plugin code does not open the network. It does not use `socket`, `http`, `urllib.request`, `pickle`, `ctypes`, `eval` or `exec`.
- For YAML, use `devkit_config.yaml_subset`. For a closed schema, use `devkit_config.strict`.
- Each module has a test, and each module has at least 80% coverage.
- The reason is a small blast radius: no supply chain, no install step and a short start time. `python3` runs each hook and each check.
- `python -m devkit_lints.lint_imports` and `make coverage-files` are the checks.

## 8. Context layers

- Layers: L0 root `AGENTS.md`, L1 these rules, L2 folder `AGENTS.md`, L3 spec and design, L4 skill. Stop at the first file that answers.
- Before the first read of a task, run `python3 -m devkit_context for <paths>`. Open its rows in order with the Read tool, and no other file.
- To find a document, run `python3 -m devkit_context find --kind <kind> --tag <tag>`, not Grep. `tags` lists the tags.
- Before you cite a document as a rule, run `python3 -m devkit_context validate <path>`. CV-04: read the code.
- A `record` tells what happened. It is not a rule.
