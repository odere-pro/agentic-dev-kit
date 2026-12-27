---
description: "The site of the marketplace on GitHub Pages: one guide page that reads the plugin files at build time."
tags: [agents, site]
timestamp: 2026-12-27T17:05:48Z
---

# site

**Bottom line:** This Astro app is the guide to the marketplace. It is one page, and it reads the plugin files at build time, so it never holds a second copy of a fact.

## Why

A new reader must learn what the marketplace is, pick a plugin and start a first skill. One page with one order does this without a clone of the repo. The READMEs, the front matter and `marketplace.json` already hold the facts. The build stops when a fact is missing, so an old page cannot go live.

## How

| Path | What it holds |
|---|---|
| `src/catalog/catalog.ts` | The plugins, the skills, the agents and the hooks of the repo |
| `src/catalog/documents.ts` | It reads a Markdown file, one section of it or some rows of the settings table. It changes each relative link into a place of the guide or a file on GitHub |
| `src/catalog/parts.ts` | The parts of the guide and their sections, in the order of the page. The sidebar, the outline, the search and the headings read it |
| `src/catalog/minutes.ts` | The reading time of each part, from the words of the built part at 200 words a minute |
| `src/content/needs.ts` | One short line for each plugin: the need that it answers. This is the only plugin text that the site holds |
| `src/content/settings.ts` | The settings that the guide shows. The README holds the full table |
| `src/parts/` | The text of the parts. `PluginPart.astro` makes the part of each plugin |
| `src/layouts/`, `src/components/` | The frame, the sidebar, a heading with its place, a table with two columns and the command block |
| `src/pages/` | `index.astro` puts the parts in order. `404.astro` answers a wrong address |
| `tests/` | `site.test.ts` reads the built page and the repo files. `documents.test.ts` tests the links, the sections, the settings and the reading time |

- **Commands:** `make site-install`, `make site-dev` and `make site-check`. They need Node 26 and pnpm. `make check` does not run them.
- **Publish:** `.github/workflows/pages.yml` runs `make site-check` on each pull request. A push to `main` also publishes the site.
- **New plugin:** add its line to `src/content/needs.ts`, and write the section "Use it" in its README. The build stops without them.
- **New hook event:** add its words to `MOMENTS` in `src/catalog/catalog.ts`.
- **New section:** add it to `src/catalog/parts.ts`, and use its id in a `Topic`. A test compares the outline with the page.
- **Place of a skill or an agent:** its id is the plugin name and its own name, such as `reg-check-gdpr`. A search result goes to it.
- **Long text:** the guide holds steps and short facts. The reference text stays in the README, behind the link "Full reference".
- **Components:** they come from `@odere-pro/ui-components-kit-astro`. Before you change a page, use the skills of `astro-kit`.
- **Styles:** `src/styles/site.css` sets the widths, the type sizes and the bar on a phone. Its rules are not in a layer, so they win over the rules of the kit.
- **Spaces:** `compressHTML: true` in `astro.config.mjs` keeps the space of a line break before a link or a code word. The default of Astro removes it. A test finds a joined word.
- **Address:** the site is in the folder `/agentic-dev-kit/` of its host. Make each link to a page or a file of the site with `to()` from `src/site.ts`. A link to a place of the guide is `#` and its id.
