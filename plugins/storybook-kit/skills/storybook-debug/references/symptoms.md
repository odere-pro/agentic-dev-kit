---
description: "Symptoms of Storybook 11 failures, with a way to confirm each one and a fix."
tags: [reference, storybook-kit]
timestamp: 2026-12-22T12:00:00Z
---

# Symptoms

Bottom line: when a story test fails without a cause, run `npx vitest run` and read the `Caused by:` line.

## Blank canvas

| Symptom | How to confirm | Cause and fix | Cite |
|---|---|---|---|
| Canvas is blank, but the render test passes | Assert one visible element in `play` | A decorator does not return the story. Return it. | [SB-313] |
| Canvas stays blank after two quick story switches, with no error | `#storybook-root` is empty, and the stories have an async cleanup | Cleanup race, not fixed in 11.0.8. The fix is in 11.1.0-alpha.3. Reload, or shorten the cleanup. | [SB-345] |
| `No Preview` on a production build that you serve locally | Another server works | The `serve` package rewrites `/iframe.html`. Use `npx http-server storybook-static`. | [SB-346] |

## Failed build

| Symptom | How to confirm | Cause and fix | Cite |
|---|---|---|---|
| Build exits 0, but stories are broken | Run the story tests | `build` passes a component that throws, a blank decorator and a removed parameter. Gate on tests. | [SB-347] |
| Build exits 1 | Read the log for a preview import or a story id | A preview import does not exist, or two stories have one id. Fix that file. | [SB-347] |
| `Could not resolve entry module .../mocker-runtime.template.js` | `npx storybook doctor` shows mixed versions | `storybook` moved without the `@storybook/*` packages. Put all on one version. | [SB-348] |
| Manager build error on an unresolved import | `doctor`, then `pnpm-workspace.yaml` | Mixed versions or an old addon. Upgrade skips pnpm catalogs: edit them, then dedupe. | [SB-349] |
| `only import/exports are supported` | The error names an `.mdx` file and a plugin | Two plugins process MDX (Markdown with components) files. Remove the app plugin in `viteFinal`. | [SB-350] |
| Vue build is many times slower with `vue-component-meta` | Time a build with docgen off | Regression from 10.5.0, fixed by 10.5.9. Upgrade, or use `build --test`. | [SB-351] |

## Tests

| Symptom | How to confirm | Cause and fix | Cite |
|---|---|---|---|
| `Failed to import test file <path>` with no cause | Run `npx vitest run` | `storybook tools test run` hides the cause. Plain Vitest prints it. | [SB-352] |
| That path is `setup-file-with-project-annotations.js` | Read `Caused by:` | The preview file or an addon preview is broken, for example a missing CSS import. | [SB-305] |
| That path is a `*.stories.*` file | Read `Caused by:` | The story file is broken. An exported number gives `Cannot create property 'parameters' on number '3'`. | [SB-305] |
| That path is `vitest-plugin/setup-file.js` | Check for a linked `node_modules` | The addon files are outside the project root. Keep `node_modules` inside it. | [SB-305] |
| `Failed to fetch dynamically imported module` or `Cannot connect to the iframe` in CI, in random files | It passes locally | Open bug under load. Shard, try `isolate: false`, and remove dead development proxy calls. | [SB-353] |
| Many suites fail after `optimized dependencies changed. reloading` | Run with `DEBUG=vite:deps` on an empty cache | Vite optimizes dependencies during the run. Add the named packages to `optimizeDeps.include`. | [SB-354] |
| First cold run fails on React stories with vector images from `vite-plugin-svgr` | Delete `node_modules/.vite` and `node_modules/.cache` | Two React copies. Upgrade to 11.0. | [SB-355] |
| Slow or flaky tests on Vite 6 | The version is below 11.0.2 | Vite never scans addon previews. Upgrade to 11.0.2 or later. | [SB-356] |
| Results differ between the Interactions panel and Vitest | Compare both environments | They are different environments. | [SB-357] |

## Versions

| Symptom | How to confirm | Cause and fix | Cite |
|---|---|---|---|
| `doctor` says all is good, but stories fail | Run the story tests | `doctor` checks packages, not stories. | [SB-347] |
| You suspect package drift | `npx storybook doctor` | `doctor` reports mismatched and duplicate packages. `dev` and `build` do not check this. | [SB-358] |

## Styles and static build

| Symptom | How to confirm | Cause and fix | Cite |
|---|---|---|---|
| Styles are missing in stories | Inspect the preview frame for the stylesheet | Import global CSS in `.storybook/preview.*`. For Angular, add `styles` to both Storybook targets. | [SB-359] |
| A story is narrow or has a wrong background only after another story | Reload the page: the fault is gone | A `play` function set a style on `canvasElement` and did not restore it. Return a cleanup from `beforeEach`. | [SB-458] |
| Odd global background or colours | The rule comes from the preview head | Error overlay style leak from 10.2.0. Upgrade to a release after April 2026. | [SB-360] |
| `404` for `sb-manager/_manager-chunks/` on GitHub Pages | Network tab | Jekyll skips `_` folders. Use 11.0.4 or later, or add `.nojekyll`. | [SB-361] |
| Assets load in development but not under a sub path | Requests go to the domain root | Absolute asset addresses. Use relative paths or imports. | [SB-362] |
| Wrong `public/` files or a broken `index.json` | Compare `public/` with the output | On 11, `publicDir` is the first `staticDirs` entry, and Storybook files win. Drop `publicDir: false`. | [SB-302] |

## More evidence

- `storybook dev --smoke-test` exits 1 on builder warnings. The Vite builder gives no development statistics. [SB-363]
- Add `--loglevel debug` for more output. [SB-364]
- `npx storybook info` prints system and package versions for a bug report. [SB-365]
- `npx storybook@<version> sandbox` creates a clean project to reproduce a fault. [SB-366]
