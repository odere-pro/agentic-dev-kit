---
description: "Main and preview configuration of Storybook 11, with builder, tags, sorting and server security."
tags: [reference, storybook-kit]
timestamp: 2026-12-22T12:00:00Z
---

# Storybook 11 configuration

Bottom line: Write `main` as a typed ECMAScript module, and drop the keys that 11 removed.

## Requirements and main file

- Storybook 11 requires Node.js 22.12 or newer and TypeScript 5.9 or newer. [SB-170]
- `main.*` must be a valid ECMAScript module, with no `require`, `__dirname` or `__filename`. [SB-171]
- For JavaScript projects, `storybook init` writes `main.mjs`. [SB-171]
- Only `framework` and `stories` are required fields. [SB-172]

```ts
import { defineMain } from '@storybook/react-vite/node';

export default defineMain({
  framework: '@storybook/react-vite',
  stories: ['../src/**/*.stories.@(ts|tsx)'],
});
```

- `stories` takes globs or `{ directory, files, titlePrefix }` objects. [SB-123]
- `docs` in main has only `defaultName` and `docsMode`. `docs.autodocs` is gone. [SB-173]
- `storybook dev` writes `storybook.lock` in the config folder and asks you to commit it. [SB-174]

## Builder

- The Vite builder requires Vite 6.3 or newer. Set the builder with `framework.options.builder`. [SB-175, SB-176]
- Keep settings in `vite.config.*`. Of the Vite `build` options, only `build.target` carries over. [SB-175]
- Set other options in `viteFinal(config, { configType })`, usually with `mergeConfig`. [SB-175]
- Turn off `experimental.bundledDev` in `viteFinal`. Import Markdown text with `?raw`. [SB-175]

## Features and component types

- Core tools such as `actions`, `controls`, `viewport` and `backgrounds` default to on. They are not addon packages. [SB-177]
- Remove `changeDetection`, `experimentalReview` and `legacyDecoratorFileOrder` from `features`. [SB-178]
- `features.docgenServer` reads component types on the server. It is on for React and Svelte, and some other Vite frameworks, with a usable `typescript`. [SB-106]
- The server reader ignores `propTypes` and options such as `propFilter`. [SB-106]
- `typescript.reactDocgen` works only with `docgenServer: false`, and Storybook 12 removes it. [SB-179]
- Props can go missing when no story or preview file imports a `declare module` file. [SB-180]
- Import that file in preview, or set `typescript.docgenTsconfig: 'full'`. [SB-180]

## Tags and sorting

- Declare tags in main as `{ name: { defaultFilterSelection, hideFromSidebar, hideFromAutodocs, hideFromFilterPanel } }`. [SB-181]
- `excludeFromSidebar`, `excludeFromDocsStories` and manager `sidebar.filters` are gone. [SB-181]
- Sort with `storySorts` in main. Storybook no longer reads `parameters.options.storySort`. [SB-182]
- Move an old setting with `storybook automigrate story-sort-to-main`. [SB-182]
- A sorter is a config object, an order array or a compare function that runs in Node.js. [SB-182]
- Addon sorters run before your array. Write `storySorts: (existing = []) => [mine, ...existing]` to win. [SB-182]

## Preview, assets and manager

- Import global style sheets in `.storybook/preview`. Files linked from `preview-head.html` do not reload hot. [SB-183]
- The `layout` parameter takes `centered`, `fullscreen` or `padded`, which is the default. [SB-183]
- `staticDirs` takes strings or `{ from, to }`. Vite `public/` is served first, and `staticDirs` win. [SB-184]
- Only environment variables with the `STORYBOOK_` prefix reach the preview. [SB-185]
- The build holds those values as text, so put no secret in them. [SB-185]
- In `addons.setConfig`, put layout keys under `layout` and `enableShortcuts` under `ui`. [SB-186]

## Commands and tests

- `storybook dev` does not open a browser now. Pass `--open`. [SB-187]
- `storybook build --test` applies `build.test`, and it keeps the coverage addon by default. [SB-188]
- `@storybook/test-runner` does not work with 11. Use `@storybook/addon-vitest` with Vitest 4 or newer. [SB-188]
- Do not call `setProjectAnnotations` in its setup files, because it throws. [SB-188]
- The sidebar marks new and changed stories in `storybook dev` only. This feature requires git. [SB-189]

## Security of the development server

- `core.allowedHosts` lists the accepted `Host` headers. Add proxy or custom host names. [SB-176]
- `allowedHosts: true` opens the server to DNS rebinding attacks. [SB-176]
- Only pages on `localhost` or `127.0.0.1` can embed the development server in a frame. [SB-190]
- A network address, a tunnel or a custom host shows a blank frame. [SB-190]
- `security.insecureRemoteIframeEmbed: true` removes that block. A built Storybook does not have it. [SB-190]
