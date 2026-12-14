---
description: "The guide to the ste skill of house-rules."
tags: [readme, house-rules, skills]
timestamp: 2026-12-13T20:57:59Z
---

# ste

Writes, rewrites, audits or fixes software documentation in Simplified Technical English.

## What it does

The model picks one mode. For a file, a command suggests the profile and at most 3 vocabularies, and the model writes the text. Before an amend of a commit, a command checks that HEAD is not pushed and that nothing is staged. A second command does this check again and then changes the message of HEAD. The checker finds 6 types of finding in Markdown, source comments and commit messages. The model fixes each finding and runs the checker again, at most 3 times.

## Commands

```bash
uv run python -m devkit_lints.ste_check <file> --profile <profile> --vocab <n,n,n>
uv run python -m devkit_lints.ste_check --commit-msg <file>
uv run python -m devkit_lints.ste_check --same-code <old> <new>
uv run python -m devkit_lints.ste_commit --range <a>..<b>
uv run python -m devkit_lints.ste_check --suggest <file>
uv run python -m devkit_lints.ste_commit --amend-check
uv run python -m devkit_lints.ste_commit --amend message.txt
```

## Code

| Module | Test |
|---|---|
| `src/devkit_lints/ste_check.py` | `src/devkit_lints/test_ste_check.py` |
| `src/devkit_lints/ste_commit.py` | `src/devkit_lints/test_ste_commit.py` |
| `src/devkit_lints/ste_prose.py` | `src/devkit_lints/test_ste_prose.py` |
| `src/devkit_lints/ste_source.py` | `src/devkit_lints/test_ste_source.py` |
| `src/devkit_lints/ste_rules.py` | `src/devkit_lints/test_ste_skill.py` |
| `src/devkit_lints/ste_suggest.py` | `src/devkit_lints/test_ste_suggest.py` |
| `src/devkit_lints/ste_amend.py` | `src/devkit_lints/test_ste_amend.py` |

## Evals

- `ste-trigger`
- `ste-audit`
- `ste-fix-docs`
- `ste-fix-keep-domain-words`
- `ste-fix-python`
- `ste-commit-amend`

## References and examples

- [references/rules.md](references/rules.md) is the full standard.
- [references/examples.md](references/examples.md) has before and after pairs for each profile.
- The 8 vocabularies give the approved terms for each domain: [1](references/vocabulary-1-system-design-and-architecture.md), [2](references/vocabulary-2-frontend-and-ui.md), [3](references/vocabulary-3-backend-and-data.md), [4](references/vocabulary-4-delivery.md), [5](references/vocabulary-5-testing-and-quality.md), [6](references/vocabulary-6-infrastructure-and-operations.md), [7](references/vocabulary-7-security-and-privacy.md), [8](references/vocabulary-8-ai-and-agentic-development.md).
- [examples/checker.md](examples/checker.md) shows the checker output on a file with faults.
- [examples/suggest.md](examples/suggest.md) shows the profile and the vocabularies that the command suggests.
- [examples/amend-check.md](examples/amend-check.md) shows the check before an amend.

## Limits

The checker finds 6 types of finding. The model checks the other rules. The suggest command reads the file name for the profile, and it counts nouns for the vocabularies. The model can overrule both when it states why. The full eval record is in [ste-evals.md](../../docs/ste-evals.md); the list above names 5 of the 23 cases.
