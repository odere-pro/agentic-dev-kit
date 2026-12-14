---
description: "The guide to the frontmatter skill of house-rules."
tags: [readme, house-rules, skills]
timestamp: 2026-12-14T09:31:20Z
---

# frontmatter

Code writes and checks the front matter block. The model picks the description and the tags, and never changes a timestamp.

## What it does

The command `devkit_context stamp` adds a block to a new file. The command `devkit_context restore` puts a block back on a file that a generator wrote again. The command `devkit_context tags` counts the files of each kind and scope. The lint `lint_frontmatter` gives one line with a code FB-01 to FB-07 for each fault. The output holds paths, codes, counts and front matter values, and no line of a file body.

## Commands

```bash
uv run python -m devkit_lints.lint_frontmatter --root tests/fixtures/frontmatter/good
uv run python -m devkit_context tags --root tests/fixtures/frontmatter/good
```

## Code

| Module | Test |
|---|---|
| `src/devkit_lints/lint_frontmatter.py` | `src/devkit_lints/test_lint_frontmatter.py` |
| `src/devkit_context/__main__.py` | `src/devkit_lints/test_skill_example_frontmatter.py` |

## Evals

- `frontmatter-trigger`
- `frontmatter-behaviour`
- `frontmatter-no-trigger`

## References and examples

- [references/block.md](references/block.md): The block, the tags and the finding codes.
- [examples/lint-frontmatter.md](examples/lint-frontmatter.md): an example run.
- [examples/devkit-context.md](examples/devkit-context.md): an example run.

## Limits

- The report gives the path, the code and the message of each finding only. It never quotes a line of a file body.
- The lint is off until `devkit.toml` has a `[frontmatter]` table. The commands then use the default kinds.
- The command `devkit_context stamp` refuses a file that has a block (WR-01) and a block that is not good. Then the file does not change.
- The code FB-07 needs a git reference: `--base <ref>`. Without it, the lint does not compare timestamps.
