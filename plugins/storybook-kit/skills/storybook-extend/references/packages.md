---
description: "Facts for a published addon, a framework or renderer package and internal imports in Storybook 11."
tags: [reference, storybook-kit]
timestamp: 2026-12-22T12:00:00Z
---

# Publishable packages

Bottom line: copy a current package as the model, because several official templates are stale.

## Published addon

- The addon-kit layout has `src/manager.tsx`, `src/preview.ts`, `src/index.ts`, `src/preset.ts` and root re-export files. [SB-446]
- `package.json` holds `bundler` with `managerEntries`, `previewEntries` and `nodeEntries`. [SB-446]
- Addon-kit builds ECMAScript modules only with `tsup`. It keeps `react`, `react-dom` and `@storybook/icons` external. [SB-447]
- Keep `react` as a development dependency, unless the addon renders React inside the preview. [SB-448]
- Declare the peer `storybook: ^11.0.0`, or add `^10.0.0`, and test on Node 22.12 or later. [SB-449]
- The docs `package.json` sample on writing addons is stale: version 9 and CommonJS exports. Do not copy it. [SB-449]

## Stale values in addon-kit

| Value in addon-kit | Use instead | Cite |
|---|---|---|
| `NODE_TARGET` is `node20.19` | `node22.12` | [SB-447] |
| Peer `storybook: "*"` | `^11.0.0` | [SB-447] |
| `typescript ^5.8.3` | TypeScript 5.9 or newer | [SB-447] |

## CSF Next and registration

CSF means Component Story Format.

- Export a factory: `export default () => definePreviewAddon(annotations)`, with `definePreviewAddon` from `storybook/internal/csf`. [SB-449]
- Users add `addons: [myAddon()]` in `definePreview`. [SB-449]
- Keep both registrations: the name in main `addons`, and the factory in `definePreview` for types. [SB-448]
- `definePreview` also accepts an old `import * as x from "addon/preview"` value, which adds no types. [SB-450]

## Imports and catalog

- Import interface components from `storybook/internal/components` and style helpers from `storybook/theming/emotion`. Import icons from `@storybook/icons`. [SB-451]
- `storybook/internal/*` changed heavily in 11, so treat it as unstable across majors. [SB-420]
- Detect a feature before use, such as `typeof csfTools.parseModule === "function"`. [SB-420]
- Put `storybook-addon` as the first keyword, then the category. Set `storybook.displayName`, `icon` and the framework lists. [SB-452]
- Some community packages do not load on 11 until an update, such as `msw-storybook-addon`, which needs a migration. [SB-453]

## Framework and renderer packages

- A framework joins a builder and a renderer. Its preset exports `core` with both, and `viteFinal` if necessary. [SB-454]
- It needs the exports `.`, `./preset` and `./package.json`, and a `StorybookConfig` type. [SB-455]
- With a `./preview` export, register it through `previewAnnotations`. [SB-455]
- Community names have the form `storybook-framework-<renderer>-<builder>`. [SB-455]
- The docs framework template is stale: CommonJS, version 9 and Node 20. Version 11 is ECMAScript modules only. [SB-455]
- The page on new frameworks is outdated. `storybook/internal/server` is not in the 11.0.8 export map. [SB-456]
- A renderer turns the story result into page elements. Its render context has `title` and `name`, not `kind` or `story`. [SB-410]
