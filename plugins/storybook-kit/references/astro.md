---
description: "Astro support for Storybook 11 through a community framework, and how to judge one."
tags: [reference, storybook-kit]
timestamp: 2026-12-22T12:00:00Z
---

# Astro in Storybook 11

Bottom line: Use `@storybook-astro/framework` 2.1.0 or newer, and expect no Controls in static builds.

## Versions

- Astro support is the community package `@storybook-astro/framework`, outside the Storybook repository. [SB-142]
- Version 2.1.0 accepts Astro 6 or 7 and Vite 7 or 8. It accepts Vitest 4.1 or 5 and TypeScript 5 or 6. [SB-143]
- It requires Node.js 22.19 or 24 and newer. Keep `@storybook/builder-vite` at the `storybook` version. [SB-143]
- Astro 5 requires the 1.x line, which gets only critical and security fixes until 2027-03-05. [SB-144]
- Storybook 11.0.8 requires framework 2.1.0, or 1.19.2 on the 1.x line. [SB-145]
- With 2.0.x, props tables and story snippets fail, also for React components with server docs. [SB-145]
- Do not install the `@next` tag, because it points to an old 1.16.0 build. Use `latest`. [SB-146]
- `npm create storybook` detects Astro and adds no example stories. Storybook 10 does not detect it. [SB-147]
- The generator selects the Vite builder and installs `@storybook/builder-vite`. [SB-148]
- `npx storybook skills <id>` works in an Astro project and names this package as the import. [SB-122]

## Stories

- `args` become `Astro.props`. Put slots in `args.slots`, as HTML strings or components. [SB-149]
- Component tags inside a slot string do not compile. [SB-149]
- Sanitizing removes `data-*`, `<nav>` and `<header>` from slot strings. Set `sanitization: { enabled: false }` to stop it. [SB-150]
- A React, Vue, Svelte, Preact or Solid story requires `parameters.renderer` and the matching Storybook renderer. [SB-151]
- Since 2.1.0, the framework reads the UI integrations from `astro.config`. [SB-152]
- An Astro decorator returns `{ component, props, slots }`, an HTML string around `Story()`, or an Astro component. [SB-153]
- A React or other framework component cannot decorate an Astro story. [SB-153]
- Layouts do not render. Import global style sheets in `.storybook/preview`. [SB-154]
- Development does not apply `astro.config` path aliases to story files. Copy them into `viteFinal`. [SB-154]
- Development reads only a part of `astro.config`, and the `local` font provider fails there. [SB-154]

## Render modes

- In development, the Astro server renders each story again after an edit or a Controls change. [SB-155]
- A development render stops after 5000 ms, and no option changes that limit. [SB-156]
- `renderMode` defaults to `static`: the build renders each Astro story once and disables its Controls. [SB-157]
- A static build does not pre-render a story that overrides the meta `component`. [SB-153]
- In static builds, decorators run once, and `meta.story()` stories render without decorators. [SB-153]
- `renderMode: 'server'` keeps Controls, and requires `framework.options.server.adapter` and a server. [SB-158]
- `server.authToken` goes into the built preview, so it is not a secret. [SB-150]

## Docs and tests

- Props tables come from JSDoc and `interface Props` in the frontmatter. [SB-159]
- Without TypeScript 5 or 6, the framework skips descriptions and props tables, and prints that. [SB-159]
- The component manifest describes only Astro components. [SB-159]
- For `@storybook/addon-vitest`, use a separate Vitest config without `setupFiles`. [SB-160]
- Do not wrap that config in the framework `defineConfig`. Absolute `stories` paths match nothing, with no message. [SB-160]
- A Controls change after a `play` function replaces the page, and `play` does not run again. [SB-160]

## Known limits

- A project with Astro actions fails in `storybook dev` and in the build. [SB-161]
- The build fails with `@astrojs/mdx` or Starlight in `astro.config`. [SB-162]
- In server mode, a story gets the styles of other components in the same story file. [SB-163]
- A mocked island does not hydrate when the mock is a factory or a package name. [SB-164]
- The framework does not run `src/middleware`, so `Astro.locals` is empty. [SB-150]

## How to judge a community framework

- Read `npm view <pkg> peerDependencies` and the changelog. A peer range alone proves nothing. [SB-145]
- The official feature table covers React, Vue 3, Angular and Web Components as core. It does not list Astro. [SB-165]
- A missing table row is not a lack of support. The frameworks page lists Astro under Vite. [SB-166]
- The framework authoring guide gives no test for support of a new major version. [SB-167]
- Packages that read `storybook/internal/babel` or old `csf-tools` fields do not load on 11. [SB-168]
- On 2026-12-22, `storybook-solidjs-vite` 11.0.2 accepted `storybook` 11. [SB-169]
