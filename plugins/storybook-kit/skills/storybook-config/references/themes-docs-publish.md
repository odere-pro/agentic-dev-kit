---
description: "Themes, viewports, docs pages, monorepo, composition and publishing in Storybook 11."
tags: [reference, storybook-kit]
timestamp: 2026-12-22T12:00:00Z
---

# Themes, docs and publishing

Bottom line: Select themes, viewports and backgrounds with globals, and publish the static build.

## Viewports and backgrounds

- `parameters.viewport.defaultViewport` and `responsiveViewport` are gone. Storybook ignores the old key with no message. [SB-191]
- Select with `globals: { viewport: { value: 'mobile1', isRotated: false } }`, or with `initialGlobals` in preview. [SB-191]
- Define sizes in `parameters.viewport.options`, and write units in `width` and `height`. [SB-192]
- The default set has `mobile1`, `mobile2`, `tablet` and `desktop`. `storybook/viewport` exports `INITIAL_VIEWPORTS` with devices. [SB-192]
- Define colours in `parameters.backgrounds.options` as `{ key: { name, value } }`. [SB-193]
- Select with the global `backgrounds: { value: key, grid }`. The `values` and `default` keys are old. [SB-193]

## Toolbars and themes

- Declare `globalTypes` and `initialGlobals` in preview only, and read `context.globals` in a decorator. [SB-194]
- A URL such as `?globals=density:compact` selects a value, also in a static build. [SB-194]
- `globals` on a meta or story overrides the value and locks that toolbar control. [SB-194]
- `globalTypes` entries have no `defaultValue` now. Use `initialGlobals`. [SB-195]
- `@storybook/addon-themes` exports `withThemeByClassName`, `withThemeByDataAttribute` and `withThemeFromJSXProvider`. [SB-196]
- Import those decorators by name, because the default export does not hold them. [SB-197]
- Pin a theme with `globals: { theme: 'dark' }`. `parameters.themes.themeOverride` also works. [SB-198]
- `useThemeParameters` is gone. Read `context.parameters.themes ?? {}`. [SB-199]
- Set the Storybook frame theme in `manager` with `addons.setConfig({ theme })`, from `storybook/theming`. [SB-200]
- Docs pages use `parameters.docs.theme`, which defaults to light. [SB-200]

## Docs pages

- The `autodocs` tag makes a docs page, and `!autodocs` removes it. [SB-201]
- Import doc blocks from `@storybook/addon-docs/blocks`. [SB-202]
- MDX (Markdown with components) attaches with `<Meta of={Stories} />`, where `Stories` is the story module. [SB-203]
- Use `<Meta title="..." />` for a free page. Markdown tables require the `remark-gfm` package. [SB-203]
- MDX renders with React only. [SB-203]
- A free MDX page is a `docs` entry now, not a component with a `Docs` child. [SB-204]
- Set the subtitle with `parameters.docs.subtitle`. `parameters.componentSubtitle` is gone. [SB-205]
- The Code panel is on by default. Turn it off with `parameters.docs.codePanel: false`. [SB-206]
- `parameters.docs.toc: true` adds a table of contents, which hides below 1200 px. [SB-201]
- `subcomponents` adds tabs for child components, but their controls do not work. [SB-207]
- Agents read manifests. Add JSDoc descriptions and `@summary`, and exclude with the `!manifest` tag. [SB-208]

## Monorepo and composition

- Compose other Storybooks with `refs: { key: { title, url, expanded, sourceUrl } }`. Their addons do not work as usual. [SB-209]
- A package adds itself to users with `"storybook": { "url": ... }` in `package.json`. [SB-210]
- Turn that off with `refs: { 'package-name': { disable: true } }`. [SB-210]
- A composed development server on another origin also requires `security.insecureIframeMessaging: true`. [SB-211]
- A composed Storybook must publish `index.json`. The old `stories.json` fails. [SB-211]
- With several Storybooks, run each automigration once per config with `--config-dir`. [SB-212]
- For change marks on workspace packages, add `paths` in the root `tsconfig` that point to sources. [SB-189]
- The old `react-docgen-typescript` misses inherited props of workspace packages unless `include` lists them. [SB-213]

## Publish

- `storybook build` writes a static site to `storybook-static`. Any static host can serve it. [SB-214]
- For a sub path, use imported assets or relative paths, not paths such as `/img.png`. [SB-215]
- `--preview-url` and `--force-build-preview` are gone. [SB-216]
- The manager requires Chrome 147, Edge 150, Firefox 152 or Safari 26.5. [SB-217]
- For older browsers, build with `--preview-only` and open `/iframe.html?navigator=true`. [SB-217]
- Embed with a frame on `/iframe.html?id=<story-id>&viewMode=story&singleStory=true&shortcuts=false`. [SB-218]
