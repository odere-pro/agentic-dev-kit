---
description: "An example of the ste skill: the profile and the vocabularies of a file."
tags: [example, house-rules, skills]
timestamp: 2026-12-13T22:21:48Z
---

# Example: the profile and the vocabularies of a file

The file `tests/fixtures/ste/proposal.md` of this plugin is a design note. It repeats the nouns `endpoint`, `payload`, `pipeline`, `test`, `model` and `prompt` 3 times each. A test runs the same command and compares the output with this file.

```bash
uv run python -m devkit_lints.ste_check --suggest plugins/house-rules/tests/fixtures/ste/proposal.md
```

Output:

```text
--profile design-proposal --vocab 1,3,8
```

Exit code: 0.

The command prints a note on the error stream. It names the vocabularies that did not fit in the limit of 3.

```text
ste_check: excluded vocabularies 4, 5: over the limit of 3
```
