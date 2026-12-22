---
description: "Setup, interaction, accessibility and coverage facts for story tests in Storybook 11."
tags: [reference, storybook-kit]
timestamp: 2026-12-22T12:00:00Z
---

# Story tests with the Vitest addon

Bottom line: a passing story proves only that it did not throw, so assert at least one visible element.

## Setup

- `npx storybook add @storybook/addon-vitest` installs the addon, Vitest, Playwright and the browser and coverage packages. It also writes `test.projects`. [SB-301]
- The addon needs Vitest 4 or 5. It no longer creates or updates `vitest.workspace.*` files. [SB-302]
- Setup installs Vitest 5. It uses Vitest 4 when the `@types/node` range of the project conflicts, for example `^20`. [SB-303]
- Setup refuses a non-Vite builder, an unsupported framework, Vitest below 4, or Mock Service Worker (MSW) below 2. [SB-301]
- Setup also refuses a CommonJS or invalid Vitest configuration that it cannot update. [SB-301]
- On Linux outside CI, run `npx playwright install chromium --with-deps`. Setup adds `--with-deps` only in CI, macOS and Windows. [SB-301]
- With Vitest 4 or later, the browser provider is a function, not the string `"playwright"`: [SB-304]

```ts
provider: playwright({}),            // from @vitest/browser-playwright
instances: [{ browser: "chromium" }]
```

- The plugin builds the test file list from `stories` in the main configuration. It ignores your `test.include` with a warning. [SB-305]
- The generated project uses `extends: true`, so root `setupFiles` and `environment` reach story tests. Move unit settings to the unit project. [SB-306]
- Defaults are `configDir: ".storybook"` and `disableAddonDocs: true`, which mocks MDX (Markdown with components) imports. [SB-307]
- Each story has the implicit `test` tag, and `!test` removes it. `exclude` beats `include`. The report counts skipped stories, not excluded ones. [SB-308]

## Run

- `npx vitest --project=storybook` watches by default. Use `vitest run` for one pass. [SB-309]
- `npx storybook tools test run [files...]` needs no development server. It accepts `--changed`, `--stories`, `--a11y` and file path filters without `:line`. [SB-310]
- That command fails on test errors, accessibility errors, unknown story ids and unmatched filters. `--changed` with no affected story passes. [SB-311]
- The `/test-stories` agent skill runs that command. Never lower the accessibility level to make a test pass. [SB-312]
- `npx storybook tools --help` lists the tools, such as `test run`, `docs show` and `stories changed`. [SB-311]

## Interaction

- Each story is a render test, and its `play` function runs too. A story with no `play` passes with an empty canvas. [SB-313]
- A decorator that does not return the story leaves the canvas blank. Only a story with an assertion on an element fails then. [SB-313]
- Import `expect`, `fn` and `spyOn` from `storybook/test`. Take `canvas` and `userEvent` from the `play` context, and await each call. [SB-314]
- `beforeAll` runs once. `beforeEach` runs before each story and can return a cleanup. Use `afterEach` for assertions, not state reset. [SB-314]
- Destructure `mount` from the `play` context and call it. It needs a target of ES2017 or newer, and Angular does not support it. [SB-315]
- `parameters.test.restoreMocks` is `true` by default. `clearMocks` and `mockReset` are `false`, and unhandled errors fail the `play` function. [SB-316]

## Accessibility levels

- `parameters.a11y.test` takes `"off"`, `"todo"` or `"error"`. The addon sets `"todo"`, so violations only warn until you set `"error"`. [SB-317]
- With `"todo"`, a Vitest run in CI prints no accessibility output at all. [SB-318]
- A story that fails its test gives no accessibility result in the same run. Fix the test first, then read the accessibility result. [SB-319]
- Use `a11y.context` (default `"body"`), `a11y.config` and `a11y.options`. The old `a11y.element` throws `ElementA11yParameterError`. [SB-320]
- Default rules cover Web Content Accessibility Guidelines (WCAG) 2.0 and 2.1 and best practices, without `region`. Version 2.2 needs `options.runOnly`. [SB-321]
- The WCAG 2.2 rule `target-size` is off. Turn it on with `a11y.options.rules`: `{ 'target-size': { enabled: true } }`. It then fails small controls that are too near each other. [SB-321]
- The global `a11y.manual: true` stops automatic checks. The old `parameters.a11y.manual` is not the switch. [SB-322]
- CI runs return only violations and incomplete results in full. Set `a11y.options.resultTypes` for the other results. [SB-323]

## Coverage

- Coverage uses `v8` by default. `istanbul` needs `@vitest/coverage-istanbul`. The Vitest addon does not need `@storybook/addon-coverage`. [SB-324]
- Coverage is off by default. Run `vitest --project=storybook --coverage`, and find the report in `./coverage`. [SB-325]
- Coverage in the Storybook interface counts stories only, for the whole project, and not in watch mode. [SB-326]
- The interface ignores `coverage.enabled`, `reporter` and `reportsDirectory`, among other options. [SB-327]
- Coverage is global in Vitest, so `extends: false` does not isolate it from the root `test.coverage`. [SB-306]
- An open bug can crash coverage in the interface near the end of a large suite. [SB-328]
