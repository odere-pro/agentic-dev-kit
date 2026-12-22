---
description: "Svelte and SvelteKit facts for Storybook 11."
tags: [reference, storybook-kit]
timestamp: 2026-12-22T12:00:00Z
---

# Svelte and SvelteKit in Storybook 11

Bottom line: Svelte story files are part of the framework now, and SvelteKit requires version 3.

## Setup

- `@storybook/svelte-vite` requires Svelte 5 and Vite 6.3, 7 or 8. [SB-120]
- Storybook supports Svelte with Vite only. `@storybook/svelte-webpack5` is gone. [SB-108]
- Svelte support for Component Story Format (CSF) files is built into `svelte-vite` and `sveltekit`. [SB-121]
- Storybook 11 does not start while `addons` lists `@storybook/addon-svelte-csf`. [SB-121]
- Fix that with `npx storybook automigrate addon-svelte-csf-to-core`. [SB-121]
- `storybook skills write-stories` asks for `.stories.svelte` files with `defineMeta`. [SB-122]
- The story glob must include the `svelte` extension. [SB-123]

## Story files

- Import `defineMeta` from the framework package. [SB-121]
- `defineMeta` returns only `{ Story }`. Its `render` option is a default snippet with `(args, storyContext)`. [SB-124]
- Each `<Story>` requires `name` or `exportName`. The export name defaults to the PascalCase form of `name`. [SB-125]
- Give `<Story>` a `template={snippet}` or children, never both. [SB-125]
- Without `asChild`, the children go into the meta `component`, which receives the args. [SB-126]
- With `asChild`, the children are the whole story, and the component does not wrap them. [SB-126]
- Share a template as `{#snippet template(args)}` and pass `{template}` to several stories. [SB-127]
- With CSF 4, `const { Story } = preview.meta({...})` replaces `defineMeta`. [SB-128]
- The `extend` prop on `<Story>` works only for stories from `preview.meta()`. [SB-125]

## Removed syntax

- `<Meta>`, `export const meta`, `<Template>`, `legacyTemplate`, `let:args` and `let:context` are gone. [SB-129]
- `<Story>` has no `id`, `autodocs` or `source` props now. [SB-129]
- The migration tool lists the old files but does not rewrite them. [SB-129]
- The indexer skips the preprocessors of `svelte.config.js`. Syntax such as TypeScript enums outside `<style>` fails. [SB-130]
- The Svelte source decorator ignores `parameters.component`. Set `component` on meta. [SB-131]

## Component docs

- The server reads Svelte types with `svelte2tsx` and TypeScript 5.9 or 6. [SB-132]
- This includes JavaScript projects with JSDoc. TypeScript 7 gives no Svelte props docs. [SB-132]
- With TypeScript 7.1, Storybook prints a warning until you install version 5.9 or 6. [SB-106]
- `framework.options.docgen` acts only on the old builder reader, and Storybook 12 removes it. [SB-132]

## SvelteKit

- `@storybook/sveltekit` requires SvelteKit 3, Vite 8 and Svelte 5. [SB-133]
- Migrate a SvelteKit 2 project first with `npx sv migrate sveltekit-3`. [SB-133]
- `$app/stores` is gone and has no mock. Use `$app/state`. [SB-133]
- Any `parameters.sveltekit_experimental` fails. Run the `sveltekit-mocking-before-each` automigration. [SB-134]
- The framework mocks `$app/forms`, `$app/navigation` and `$app/state`, and each function is `fn()`. [SB-135]
- Import from the same module as the component, then override with `mocked()` in `beforeEach`. [SB-135]
- You can assign `page`, `navigating` and `updated` in `beforeEach` or `play`. [SB-136]
- `page.status` defaults to -1. Use `Object.assign` to set `updated.current` with correct types. [SB-136]
- `@storybook/sveltekit/navigation.mock` exports `link` and `setAfterNavigate()`. [SB-137]
- `beforeNavigate` and `onNavigate` never fire. `afterNavigate` fires once at mount with type `enter`. [SB-137]
- `@storybook/sveltekit/forms.mock` exports `formAction`, which `use:enhance` calls for `post` forms. [SB-138]
- On a docs page, stories with SvelteKit mocks throw an error. Set `docs: { story: { inline: false } }`. [SB-139]
- Storybook does not support remote functions, and the build fails when a story imports one. [SB-140]
- A story cannot load `$app/server` or private environment modules. Mock the module that imports them. [SB-140]
- `$app/env`, `$app/env/public` and `#lib` work. SvelteKit deprecates `$env/*` and `$app/environment`. [SB-140]
- Storybook serves `static/` at the root. Add a custom assets folder to `staticDirs`. [SB-141]
