---
description: "Meanings and fixes of the error codes of Storybook 11."
tags: [reference, storybook-kit]
timestamp: 2026-12-22T12:00:00Z
---

# Error codes

Bottom line: read the code in the error name, then apply the fix from the matching row.

## Form of a code

- A code is `SB_<CATEGORY>_<4 digits>`, and it is the `name` of the error. [SB-367]
- Version 11.0.8 has no docs page for each error. The message links to the docs, the migration notes or an issue. [SB-368]

## Configuration and server

| Code | Meaning | Fix | Cite |
|---|---|---|---|
| `SB_CORE-COMMON_0001`, `0002`, `0003` | `framework` is missing, invalid or not installed | Run `npx storybook automigrate`, or install the package | [SB-369] |
| `SB_CORE-COMMON_0004` | `stories` is missing or empty | List story globs in the main configuration | [SB-369] |
| `SB_CORE-COMMON_0020` | The base path is a full address, or has a query or hash | Pass a path prefix only | [SB-369] |
| `SB_CORE-COMMON_0036` | `--changed <ref>` has an unknown ref, no merge base or no git | Fetch history, such as `git fetch --unshallow` in CI | [SB-369] |
| `SB_CORE-SERVER_0002` | A preset does not load | Check installs, peer packages and version clashes | [SB-369] |
| `SB_CORE-SERVER_0003` | No builder resolves | Check `framework`, `core.builder` and monorepo hoisting | [SB-369] |
| `SB_CORE-SERVER_0004` | An import fails in the manager build | Run `npx storybook doctor` | [SB-369] |
| `SB_CORE-SERVER_0006`, `0007` | No main configuration, or it throws | Pass `--config-dir` (plugin: `configDir`), or fix the file | [SB-369] |
| `SB_CORE-SERVER_0018` | The environment blocks listening on ports | Run again outside the sandbox | [SB-369] |
| `SB_CORE-SERVER_0019` | The development server stopped during a request | Restart it and try again | [SB-369] |
| `SB_BUILDER-VITE_0001` | `--stats-json` in development mode with the Vite builder | Use it with `build` only | [SB-369] |

## Command line

| Code | Meaning | Fix | Cite |
|---|---|---|---|
| `SB_CLI_0008` | Yarn Plug'n'Play is not supported | Set `nodeLinker: node-modules` | [SB-369] |
| `SB_CLI_AUTOMIGRATE_0001` | The Storybook configuration is CommonJS | Convert it to ECMAScript modules | [SB-369] |
| `SB_CLI_INIT_0004`, `0005`, `0016` | Vitest addon prerequisite, setup or browser install failed | Fix the listed reasons, then run `storybook add` again | [SB-369] |

## Preview

| Code | Meaning | Fix | Cite |
|---|---|---|---|
| `SB_PREVIEW_API_0001`, `0010` | A story is gone from its file | Reload. Check custom indexers and loaders. | [SB-370] |
| `SB_PREVIEW_API_0002` | Render or `play` uses an implicit action argument | Pass `fn()` from `storybook/test` in `args` | [SB-370] |
| `SB_PREVIEW_API_0006` | `/index.json` does not load | Check the terminal, or deploy the whole build | [SB-370] |
| `SB_PREVIEW_API_0008`, `0009` | No stories, or an unknown story id | Check the `stories` globs and the id | [SB-370] |
| `SB_PREVIEW_API_0012`, `0015` | Wrong use of `mount`, or no call to it | Destructure `mount` and call it | [SB-370] |

## Test addon

| Code | Meaning | Fix | Cite |
|---|---|---|---|
| `SB_ADDON_VITEST_0001` | A viewport unit is not `px`, `vh`, `vw`, `em`, `rem` or `%` | Change the unit, or tag the story `!test` | [SB-370] |
| `SB_ADDON_VITEST_0002` | A setup file calls `setProjectAnnotations` | Delete the call. Keep annotations in the preview or in addons. | [SB-370] |
