---
description: "Old text to search for, new text and effect of each main breaking change in Storybook 11."
tags: [reference, storybook-kit]
timestamp: 2026-12-22T12:00:00Z
---

# Breaking changes

Bottom line: search all source for the old text, because automigrations miss files outside story and configuration files.

## Packages and tools

| Old text | New text | Effect | Cite |
|---|---|---|---|
| `@storybook/test-runner` | `@storybook/addon-vitest` on Vite, or stay on 10 | Blocks the upgrade | [SB-397] |
| `@storybook/preset-create-react-app` | `@storybook/react-vite` | Blocks the upgrade | [SB-398] |
| `nodeLinker: pnp`, `--use-pnp` | `nodeLinker: node-modules` | Yarn Plug'n'Play does not work | [SB-399] |
| `@storybook/addon-svelte-csf` | `defineMeta` from the Svelte framework package | Storybook does not start while `addons` lists it | [SB-400] |
| `<Meta`, `<Template`, `let:args` in Svelte | `defineMeta` with a `template` snippet | Manual change | [SB-401] |
| `--no-open` | Remove it, or add `--open` | `dev` no longer opens a browser | [SB-402] |
| `storybook ai` | `storybook skills setup`, `storybook tools` | Exits 1 | [SB-403] |
| `setProjectAnnotations` in Vitest setup | Delete it. Keep the call for portable stories elsewhere. | The addon throws | [SB-404] |

## Stories and configuration

| Old text | New text | Effect | Cite |
|---|---|---|---|
| `storySort` in preview | `storySorts: [{ order: [...] }]` in main | Storybook ignores the old one | [SB-378] |
| `defaultViewport`, `responsiveViewport` | `initialGlobals.viewport.value`, or story `globals` | Removed | [SB-405] |
| `componentSubtitle` | `parameters.docs.subtitle` | No fallback | [SB-379] |
| `argTypes.x.defaultValue` | `args` for the value, `table.defaultValue` for docs text | Removed | [SB-406] |
| `globalTypes` with `defaultValue` | `initialGlobals` | No initial value, and type errors on unknown keys | [SB-407] |
| `context.argTypes` | `args` | Reading it throws | [SB-408] |
| `.story =`, `.story.parameters` | `Story.storyName`, `Story.parameters` | Storybook does not read them | [SB-409] |
| `context.kind`, `context.story`, `StoryKind` | `title`, `name`, `ComponentTitle` | Removed aliases | [SB-410] |
| `sveltekit_experimental` | Mocks in `beforeEach` | The story fails | [SB-411] |
| `$app/stores` | `$app/state` | No mock | [SB-412] |
| `protanomaly`, `deuteranomaly`, `tritanomaly` | `protanopia`, `deuteranopia`, `tritanopia` | Blocks the upgrade, no automigration | [SB-413] |
| `args` keys that are not arguments, in CSF Next `preview.meta` | Declare them with `preview.type` | Type error | [SB-414] |

CSF means Component Story Format. CSF Next is its factory form.

## Addons and manager

| Old text | New text | Effect | Cite |
|---|---|---|---|
| `types.TAB` | `types.PANEL` or a `TOOL` | The tab does not show, and no automigration exists | [SB-415] |
| Top-level `showNav`, `showPanel` in `setConfig` | Nest under `layout` | Ignored without an error | [SB-416] |
| `experimental_setFilter`, `excludeFromSidebar` | `setFilter`, `hideFromSidebar` | Removed | [SB-417] |
| `WithTooltip`, `IconButton`, `TabsState` | `TooltipProvider`, `Button`, `TabsView` | Removed components | [SB-418] |
| `styled` from `storybook/theming` | `storybook/theming/emotion` | Not in the TypeScript interface | [SB-419] |
| `storybook/internal/babel` | Own `@babel/*` packages, or `csf-tools` | Removed | [SB-420] |
| `useThemeParameters` | `context.parameters.themes ?? {}` | Removed | [SB-421] |
| `mockChannel` | `new Channel({})` | Removed | [SB-422] |
| `clickEvent:` in highlights | `clickable: true`, `HIGHLIGHT_MENU_CLICK`, an `id` | Payloads without `id` do nothing | [SB-423] |
| `experimentalReview`, `changeDetection` | Delete | Both features are always on | [SB-424] |
| `toolsets`, `X-MCP-Toolsets` | Agent permissions | Disabled tools come back | [SB-425] |

## Deprecated, and silent changes

- `@storybook/nextjs` gives way to `@storybook/nextjs-vite`. Version 12 removes the old one. [SB-426]
- Builder docgen (`reactDocgen`) is deprecated. To keep it, install the `react-docgen*` packages yourself. [SB-427]
- `experimentalDocgenServer` is now `features.docgenServer`, on by default. Storybook ignores the old name. [SB-428]
- `setCustomElementsManifest` is deprecated, and version 12 removes it. [SB-429]
- `dev` now blocks remote frame embedding. No old text marks this change. [SB-430]
- `storybook/test` uses Vitest 5. A mock that you call with `new` needs a `function` or `class` body. [SB-431]
- Add `@testing-library/*`, `@vitest/spy` or `chai` yourself when you import them. [SB-431]
