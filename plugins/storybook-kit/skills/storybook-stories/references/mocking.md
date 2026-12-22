---
description: "Mocking of modules, network, providers, dates and pages in Storybook 11 stories."
tags: [reference, storybook-kit]
timestamp: 2026-12-22T12:00:00Z
---

# Mocking in Storybook 11

Bottom line: Register module mocks in preview, set their behaviour in `beforeEach`, and prefer data as args.

## Modules

- Register a mock with `sb.mock` in preview only, never in a story file. `sb` comes from `storybook/test`. [SB-236]

```ts
import { sb } from 'storybook/test';

sb.mock(import('../lib/session.ts'), { spy: true });
```

- `spy` defaults to `false`, which mocks each export. The original module still runs. [SB-236]
- Write local paths relative to preview, with the extension. Aliases and `#` paths do not work. [SB-236]
- `sb.mock` takes no factory, and `sb.unmock` does not exist. [SB-236]
- Put a `__mocks__` file next to a local module, or in the project root for a package. [SB-236]
- That file is an ECMAScript module in JavaScript with the same exports. [SB-236]
- With Webpack, automatic mocks work only for packages that ship only ECMAScript modules. [SB-236]
- Under Vite, a mocked module with a parse error loads as the real module, and logs an error. [SB-237]

## Behaviour of a mock

- Set results in `beforeEach` with `mocked(fnName).mockReturnValue(...)`. [SB-236]
- Storybook restores `fn()` mocks between stories. [SB-236]
- A standalone `fn()` requires `.mockName()` to show in the Actions panel. [SB-230]

## Other ways to replace a module

- Use `imports` in `package.json` with a `storybook` condition that points to `x.mock.ts`. [SB-236]
- Start each key with `#`, and put `default` last. Set TypeScript `moduleResolution` to `Bundler`, `NodeNext` or `Node16`. [SB-236]
- In that file, export `fn(real).mockName(...)`. Builder aliases also work. [SB-236]

## Network

- Use `msw-storybook-addon` version 3, a community addon for Mock Service Worker (MSW). [SB-238]
- With CSF 4, add `addonMsw()` to `addons`, then set handlers per story in `beforeEach`. [SB-238]
- The docs use `beforeEach`, not `parameters.msw`. [SB-238]

```ts
export const Loaded = meta.story({
  beforeEach({ msw }) {
    msw.use(http.get('/api/items', () => HttpResponse.json([])));
  },
});
```

- Migrate from version 2 with `npx msw-storybook-migrate`. [SB-238]
- Run `npx msw init ./public --save`, and list that folder in `staticDirs`. [SB-238]
- If the project has no MSW, skip the stories that fetch data, and say so. [SB-235]

## Providers

- Wrap stories with a provider decorator in a `.tsx` preview file. [SB-239]
- Change the value per story through `context.parameters`. [SB-239]
- Use globals for values that a viewer switches in the toolbar. [SB-239]

## Pages

- Build pages from components that take their data as args. [SB-240]
- Compose page args from the args of the child stories. [SB-240]
- With CSF 4, keep shared mocks in a separate module. A preview that imports a story file is circular. [SB-240]

## Dates

- The `date` control gives a timestamp, not a date object, so convert the value in your code. [SB-227]
