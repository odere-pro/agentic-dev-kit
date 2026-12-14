---
description: "Front matter tools: the block parser, the block writer and the command devkit-context."
tags: [agents, devkit_context]
timestamp: 2026-12-14T12:00:00Z
---

# devkit_context

**Bottom line:** This package reads and writes the front matter block of a Markdown file. It runs as `python -m devkit_context <command>` and exits 0 on pass, 1 on a finding and 2 on bad input.

## Why

A document that has a checked block is searchable by kind and scope. The lint `devkit_lints.lint_frontmatter` and the folder checks of `devkit_lints.structure_shape` use the parser of this package, so the block has one definition.

## How

| File | What it holds |
|---|---|
| `finding.py` | `Finding`: a frozen data class with the path, the code, the status and the message |
| `block.py` | `split_block`, `read_fields`, `parse_tags` and `block_problems` with the codes FB-02 to FB-06. `BlockRules` holds the kinds, the scopes, the features and the limits. It reads no file |
| `write.py` | `stamp` adds a block to a file that has none (WR-01 when it has one). `restore` puts the committed block back (WR-02 when the committed file has none) |
| `git.py` | `GitLog`, the interface of the git reads (`show`, `first_time`, `has_ref`), and `Git`, the real one. `show` reads `REF:./<path>`, so a root below the repo top works. A test gives a fake |
| `__main__.py` | The commands `stamp`, `restore` and `tags`. `--json` prints one object with a `schema` number. WR-03 refuses an exempt file |
| `index.py` | `Entry` and `build`: one entry for each Markdown file, with the front matter, the title, the `Bottom line` text, the headings, the line count and the links to files |
| `find.py` | `Query`, `Hit`, `find` and `cut`. A description match ranks above a title and a heading match, and a tie sorts by path. The kinds `record` and `generated` stay out unless asked for. Reads no file |
| `pack.py` | `pack` and the pure `plan`: the context pack of one change. L2 gives the folder of each path first, then the parent folders, then the neighbours of the feature map. L3 holds no `AGENTS.md` or `TODO.md`. A row over the budget `max_pack_lines` goes to `not_loaded`, and a later row that fits stays. The neighbours come from `structure_tables.feature_map` |
| `validate.py` | `validate`: the codes CV-01 to CV-06 of one document. For an `AGENTS.md`, CV-06 holds the size check and, when `[structure] file_table` is on, the file table check FS-08. `TimeLog` in `git.py` gives the last commit time |
| `commands.py` | The commands `find`, `for`, `validate` and `check`, with `--json`. Paths are from the root. A path outside the root exits 2 |
| `scaffold.py` | `new_feature` and the command `new-feature`: a feature folder with `AGENTS.md`, `TODO.md`, the marker file, one failing test and the row in the feature map. It refuses a folder that exists, a bad name and a root that is not in `[structure] roots`, and then writes no file. `--dry-run` prints the paths only |

- **Settings:** `[frontmatter]` in `devkit.toml`, read by `devkit_lints.settings.frontmatter_table`. The lint is off without the table. The commands use the defaults then.
- **Output:** paths, codes, counts and front matter values. Never a line of a file body.
- **Tests:** `test_frontmatter_*.py` next to the modules. The fixtures are in `plugins/house-rules/tests/fixtures/frontmatter/`.
- **Context tests:** `test_context_*.py` next to the modules. The fixtures are in `plugins/house-rules/tests/fixtures/context/`. A test gives a fake `TimeLog`.
- **Settings of the context tools:** `[context]` in `devkit.toml`, read by `devkit_lints.settings.context_table`: `max_root_lines`, `max_folder_lines` and `max_pack_lines`.
