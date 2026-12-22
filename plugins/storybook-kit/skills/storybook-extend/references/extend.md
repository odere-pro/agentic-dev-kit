---
description: "How to choose and build a toolbar, decorator, local addon, panel, preset or indexer in Storybook 11."
tags: [reference, storybook-kit]
timestamp: 2026-12-22T12:00:00Z
---

# Extend Storybook

Bottom line: use the smallest tool that does the job, and publish an addon only for reuse.

## Choose the smallest tool

| Need | Tool | Cite |
|---|---|---|
| Data for one story | `args` or `parameters` | [SB-432] |
| Wrap stories | Decorator | [SB-432] |
| Toolbar switch | `globalTypes` with `initialGlobals` | [SB-432] |
| Change the manager interface | `.storybook/manager` | [SB-432] |
| Node or build configuration | Preset | [SB-432] |
| Reuse in other projects | Published addon | [SB-432] |
| A new renderer and builder pair | Framework | [SB-432] |

## Toolbar and decorators

- A toolbar menu needs no addon. Add `globalTypes.<name>.toolbar` in preview, and read `context.globals.<name>` in a decorator. [SB-433]
- `globalTypes` and `initialGlobals` belong in preview only. A `globals` entry on a meta or story overrides it and disables that control. [SB-433]
- Decorators run global, then component, then story, each in definition order. The context has `args`, `globals`, `parameters` and `viewMode`. [SB-434]

## Parameters

- A story cannot remove a parameter of its meta with `undefined`: the merge ignores that value. Use `null` or an empty text, and handle it in the addon. [SB-459]

## Local addon and panel

- A local addon needs no package. Call `addons.register` in `.storybook/manager.tsx`, and put decorators in preview. [SB-435]
- A local panel with `types.PANEL`, `useParameter` and `AddonPanel` worked in a static build. It worked under a sub path, without an `addons` entry. [SB-435]
- Register with `addons.register`, then `addons.add(ID, { type, title, render, match, paramKey })` from `storybook/manager-api`. [SB-436]
- The types are `PANEL`, `TOOL`, `TOOLEXTRA`, `PREVIEW`, `experimental_PAGE` and `experimental_TEST_PROVIDER`. No `TAB` type exists. [SB-437]
- The source marks `PREVIEW`, `experimental_PAGE`, `paramKey` and `disabled` as unstable. [SB-437]
- A panel `render` gets `{ active }`. Pass it to `AddonPanel`. The docs snippet for disabled addons ignores it. [SB-438]
- Manager hooks include `useStorybookApi`, `useGlobals`, `useParameter`, `useArgs` and `useChannel`. Manager and preview talk over the channel. [SB-438]
- `addons.setConfig` takes `layout`, `ui`, `theme`, `selectedPanel`, `sidebar` and `toolbar`. [SB-439]
- Addons are interface addons or presets. [SB-440]

## Presets

- The main configuration file acts as a private preset with `viteFinal`, `managerHead` and `previewHead`. [SB-435]
- Other preset exports include `previewAnnotations`, `managerEntries`, `addons` and `previewBody`. Write them as ECMAScript modules. [SB-435]
- `babel` presets do nothing on frameworks that compile with esbuild or the Speedy Web Compiler. `managerWebpack` no longer changes the manager. [SB-435]
- To load local addon entries, list a local preset file in `addons`. It exports `previewAnnotations` and `managerEntries`. [SB-441]
- A single file in `addons` loads as a preset. Do not list a lone manager file there. [SB-442]
- An addon that Storybook cannot resolve gives only a warning. Read the log. [SB-442]
- Put project defaults in `initialGlobals`, not in `globals` of `definePreview`. [SB-443]

## Indexers

- Indexers are experimental. Set `experimental_indexers: async (existing) => [mine, ...existing]`. [SB-444]
- Each indexer has a `test` pattern and `createIndex(fileName, { makeTitle })`. [SB-444]
- Each entry needs `type` and `exportName`. Set `metaTags`, and pass a custom `title` through `makeTitle`. [SB-444]
- A source that is not CSF (Component Story Format) also needs a builder plugin that converts it. [SB-444]
- A custom `importPath` works only with Vite builders. [SB-444]
- The source types allow story and docs entries. [SB-445]
