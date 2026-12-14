---
name: frontmatter
description: "Add, check and keep the front matter block of a Markdown file: a description, the tags and a timestamp. Use when asked to add or check front matter, to stamp a new doc or a new decision record, or to keep the timestamp when you edit a doc. A SKILL.md, an agent file or a command file gets no block of this skill."
allowed-tools: Read, Glob, Grep, Bash(uv run python -m devkit_lints.lint_frontmatter*), Bash(PYTHONPATH=* python3 -m devkit_lints.lint_frontmatter*), Bash(uv run python -m devkit_context*), Bash(PYTHONPATH=* python3 -m devkit_context*)
---

# frontmatter

Code writes and checks the front matter block. The model picks the description and the tags, and never changes a timestamp.

## Steps

1. Before you add a block, run `devkit_context tags` in the form of the Commands part. It gives the kinds and the scopes that the project allows.
2. For a new Markdown file, write the content first. Then run `devkit_context stamp <path> --description "<one sentence>." --tags <kind>,<scope>`. Put the kind first. A file in a feature folder also gets the name of that folder as a tag. Do not write the block by hand.
3. After each `stamp`, run the lint `lint_frontmatter` at once, also when `stamp` printed `written`. Copy its last line into the answer. The file is not done before the lint prints 0 problems for it.
4. When you edit a document that has a block, change only the content below the block. The block lines never change: the two `---` lines, the description, the tags and the timestamp stay as they are, also when the content changes.
5. When a generator wrote a file again, run `devkit_context restore <path>` after the generator. It copies the committed block back.
6. To check the blocks, run the lint `lint_frontmatter`. Copy each finding line as the lint printed it. Fix the description or the tags of each finding, then run the lint again.
7. Do not add a block to a `SKILL.md`, an agent file, a command file or the pull request template. Their front matter belongs to a different tool. The command `devkit_context stamp` refuses them with the code WR-03.

## Commands

- Run `uv run python -m devkit_lints.lint_frontmatter`. Without `uv`, run `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m devkit_lints.lint_frontmatter`.
- Run `uv run python -m devkit_context`. Without `uv`, run `PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m devkit_context`.

## References and examples

- [references/block.md](references/block.md): The block, the tags and the finding codes.
- [examples/lint-frontmatter.md](examples/lint-frontmatter.md): an example run.
- [examples/devkit-context.md](examples/devkit-context.md): an example run.

## Limits

- The report gives the path, the code and the message of each finding only. It never quotes a line of a file body.
- The lint is off until `devkit.toml` has a `[frontmatter]` table. The commands then use the default kinds.
- The command `devkit_context stamp` refuses a file that has a block (WR-01) and a block that is not good. Then the file does not change.
- The code FB-07 needs a git reference: `--base <ref>`. Without it, the lint does not compare timestamps.
