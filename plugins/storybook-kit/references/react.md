---
description: "React, Next.js and TanStack facts for Storybook 11."
tags: [reference, storybook-kit]
timestamp: 2026-12-22T12:00:00Z
---

# React in Storybook 11

Bottom line: Use a Vite framework with React 18 or 19, and let the server read the component types.

## Versions and frameworks

- Storybook 11 requires React 18 or 19. An older version range on a framework docs page is stale. [SB-101]
- Remove `framework.options.legacyRootApi` by hand, because it blocks the upgrade. [SB-101]
- `@storybook/react-dom-shim` has no 11 release. [SB-102]
- `@storybook/react-vite` accepts Vite 6.3, 7 and 8. [SB-103]
- `@storybook/react-webpack5` stays, with Webpack 5.101 or newer and a compiler addon. Vite is the advised builder. [SB-104]
- The Create React App preset is gone and blocks the upgrade. Use `@storybook/react-vite`. [SB-105]

## Component docs

- The default reader of component types is `react-component-meta`, which runs on the server. [SB-106]
- It works with TypeScript 5.9, 6, or 7.1 and newer. It does not work with TypeScript 7.0. [SB-106]
- `react-docgen` and `react-docgen-typescript` are deprecated, and Storybook 12 removes them. [SB-107]
- With `features.docgenServer: false`, install them yourself, or the build fails. [SB-107]
- In 11.0, source snippets from the server do not follow the args. [SB-108]

## Providers

- Add application providers as project decorators in `.storybook/preview`. [SB-109]
- Addon and framework decorators always wrap outside the preview decorators. [SB-109]

## Next.js

- `@storybook/nextjs` (Webpack) is deprecated, warns at each run, and Storybook 12 removes it. [SB-110]
- Migrate with `storybook automigrate nextjs-to-nextjs-vite`. [SB-110]
- `@storybook/nextjs-vite` is the advised framework. The lowest Next.js version is 15, and 16 works. [SB-111]
- The Webpack framework dropped most Node.js polyfills, such as `path` and `crypto`. Add `resolve.fallback` in `webpackFinal`. [SB-112]
- For `next/navigation`, set the parameter `nextjs.appDirectory: true`. The default is `false`. [SB-113]
- Override router values with the parameter `nextjs.navigation`. [SB-113]
- Mocks are in `@storybook/nextjs-vite/cache.mock`, `headers.mock`, `navigation.mock` and `router.mock`. [SB-113]
- React Server Components (RSC) support is experimental. Set `features: { experimentalRSC: true }`. [SB-114]
- That flag wraps stories in Suspense, so async components render in the browser. [SB-114]
- Turn it off for one story with the parameter `react.rsc`. Mock all access to Node.js that only the server has. [SB-114]

## TanStack Router and Start

- Use the `@storybook/tanstack-react` framework. It wraps each story in a router that lives in memory. [SB-115]
- It requires `@tanstack/react-router` 1.168.10 or newer and Vite 6.3 or newer. [SB-115]
- Migrate from `react-vite` with `npx storybook automigrate`, then delete your router decorators. [SB-115]
- Put router settings under the parameter `tanstack.router`, such as `route`, `path`, `params` and `query`. [SB-116]
- The same key also takes `routeOverrides`, `context` and `useRouterContext`. [SB-116]
- The results of `createServerFn().handler()` become mock functions. [SB-117]
- Other server modules require a `__mocks__` file and a mock registration in preview. [SB-117]
- The framework does not set up TanStack Query. Share one `QueryClient` between router `context` and a provider decorator. [SB-118]
- Clear that client in `beforeEach`. [SB-118]
- The framework does not support React Server Components. [SB-119]
