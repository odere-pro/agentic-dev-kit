---
description: "Component Story Format 3 and 4 in Storybook 11, with args, tags, play functions and removed forms."
tags: [reference, storybook-kit]
timestamp: 2026-12-22T12:00:00Z
---

# Story format in Storybook 11

Bottom line: Follow the format of the project, and never mix two formats in one file.

## Two formats

- Component Story Format (CSF) 3 has a default meta export and named story objects. [SB-219]
- Type CSF 3 with `satisfies Meta<typeof C>` and `StoryObj<typeof meta>`. [SB-219]
- CSF 4, also named CSF Next, supports React, Vue 3, Angular, Web Components, Svelte and Solid. [SB-219]
- In CSF 4, `definePreview` comes from the framework package and is the default export of preview. [SB-172]

```ts
import preview from '../.storybook/preview';
import { Button } from './Button';

const meta = preview.meta({ component: Button });

export const Primary = meta.story({ args: { primary: true } });
export const Small = Primary.extend({ args: { size: 'small' } });
```

- List addon previews in `definePreview({ addons: [...] })` to get their types. [SB-172]
- Read the values of another story from `Story.composed.args`. Direct `Story.args` is deprecated. [SB-212]
- Convert from CSF 3 with `npx storybook automigrate csf-factories`. Then delete `.storybook/vitest.setup.ts`. [SB-212]
- Each key in meta `args` must be a prop or a declared arg. Declare extra ones with `preview.type<{ args }>().meta()`. [SB-220]
- An arg set to `fn()` has the prop type. Use `mocked(args.onX)` to reach the mock methods. [SB-221]
- Angular and Web Components args are `Partial`, so TypeScript does not enforce required props. [SB-222]
- `story.test()` is experimental and requires `features.experimentalTestSyntax`. [SB-172]

## Names and static fields

- Write `title`, `id`, `tags`, `includeStories` and `excludeStories` as literal values. [SB-223]
- The lint rule `storybook/static-csf-properties` reports dynamic values. [SB-223]
- An exported number breaks the import of the whole CSF file. [SB-219]
- Without `title`, Storybook takes it from the file path. A meta `id` keeps links stable after a rename. [SB-224]
- A `|` in `title` makes no sidebar group. `Forms|Button` gives the id `forms-button`. [SB-224]
- A duplicate story id makes `storybook build` exit with code 1. [SB-224]

## Args, tags and order

- Args merge one level deep, parameters merge deeply, and arrays replace. Decorators and tags add up. [SB-172]
- A story parameter with the value `undefined` keeps the value of the meta. [SB-459]
- Story decorators wrap first, then meta decorators, then preview decorators. [SB-172]
- `dev`, `manifest` and `test` tags are implicit. `autodocs`, `play-fn` and `test-fn` are not. [SB-225]
- Remove a tag with `!tag`. `!dev` with `autodocs` gives a story that shows only in docs. [SB-225]
- `beforeEach` runs before render and can return a cleanup. `afterEach` is for assertions, not cleanup. [SB-172]
- `beforeAll` works only in preview. [SB-172]
- Change args from a story with `useArgs` from `storybook/preview-api`. Do not mix it with React hooks. [SB-226]
- URL args accept only letters, digits, spaces, `_`, `-` and special forms such as `!null`. [SB-226]
- Controls take `argTypes.<arg>.control`, `mapping` and `if`. [SB-227]
- Loaders run in parallel into `context.loaded`. Prefer args. [SB-228]

## Play functions

- `play` receives `canvas` and `userEvent`. Await each interaction. [SB-229]
- A style that `play` sets on `canvasElement` or on the document stays on the next story in the browser. Restore it in the function that `beforeEach` returns. [SB-458]
- Use `screen` for dialogs outside the canvas. Import `expect`, `fn` and `waitFor` from `storybook/test`. [SB-229]
- Make action args with `fn()`. Args from `argTypesRegex` are not spies for `play`. [SB-230]
- `storybook/test` uses Vitest 5. A mock that code calls with `new` requires a `function` or `class` body. [SB-231]
- Install `@testing-library/*`, `@vitest/*` or `chai` yourself if your code imports them. [SB-231]

## Removed

- `Story.story = {...}` and `storiesOf` no longer work. [SB-232]
- `context.argTypes` is gone, and a read of it throws. [SB-233]
- `argTypes.<name>.defaultValue` is gone. Use `args`, or `table.defaultValue.summary` for docs text. [SB-195]

## Agent skills

- `npx storybook skills <id>` prints instructions that match the installed version. [SB-122]
- The ids are `component-docs`, `write-stories`, `test-stories`, `ui-review` and `setup`. [SB-122]
- The old `/stories` and `/write-story` skills and `storybook ai` are gone. [SB-234]
- Write one story for each reachable state, and add `play` to interactive components. Never call real services. [SB-235]
