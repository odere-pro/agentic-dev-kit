---
description: "The guide to the context skill of house-rules."
tags: [readme, house-rules, skills]
timestamp: 2026-12-14T10:23:29Z
---

# context

Code gives the files to read. Run `for` before the first read, `find` when the pack does not answer, and `validate` before you cite a document as a rule.

## What it does

The command `devkit_context for` gives the context pack of one change. Each row has the layer, the path, the kind, the line count and the description. The command `devkit_context find` gives the documents of a kind, a tag or a text. The command `devkit_context validate` gives the findings CV-01 to CV-06 of one document. The output holds paths, codes, counts and front matter values, and no line of a file body.

## Commands

```bash
uv run python -m devkit_context for src/alpha/one.py --root tests/fixtures/context/good
```

## Code

| Module | Test |
|---|---|
| `src/devkit_context/__main__.py` | `src/devkit_context/test_skill_example_context.py` |

## Evals

- `context-trigger`
- `context-behaviour`
- `context-no-trigger`

## References and examples

- [references/layers.md](references/layers.md): The layers, the pack and the codes.
- [examples/devkit-context.md](examples/devkit-context.md): an example run.

## Limits

- The commands print paths, codes, counts and front matter values. They never print a line of a file body.
- The command `for` keeps each L0 and L2 row. It moves the L3 rows to `not_loaded` when the sum of the lines is more than max_pack_lines.
- The commands `find` and `for` leave out the kinds `record` and `generated` unless `--records` is given.
- The code CV-04 needs the git history. A document with no commit gets no CV-04.
