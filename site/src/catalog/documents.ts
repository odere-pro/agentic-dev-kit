import { posix } from 'node:path';
import {
  type MarkdownTree,
  groupSections,
  parseMarkdown,
} from '@odere-pro/ui-components-kit-markdown';
import { github, to } from '../site.ts';
import { plugins, skills } from './catalog.ts';
import { exists, isFolder, read } from './files.ts';

const pages = new Map<string, string>([
  ['README.md', '/settings/'],
  ['CHANGELOG.md', '/changelog/'],
  ...plugins.map(({ readme, address }): [string, string] => [readme, address]),
  ...skills.flatMap(({ readme, address }): [string, string][] => [
    [readme, address],
    [readme.replace(/README\.md$/, 'SKILL.md'), address],
  ]),
]);

export const onGithub = (path: string): string =>
  `${github}/${isFolder(path) ? 'tree' : 'blob'}/main/${path}`;

export function resolveLink(from: string, address: string): string {
  const [target = '', place] = address.split('#');
  const path = posix.join(posix.dirname(from), target).replace(/\/$/, '');
  const page = pages.get(path);
  if (page) return to(page);
  if (path.startsWith('..') || !exists(path)) throw new Error(`${from}: no file at ${address}`);
  return `${onGithub(path)}${place ? `#${place}` : ''}`;
}

export const documentAt = (path: string, idPrefix?: string): MarkdownTree =>
  parseMarkdown(read(path), { idPrefix, resolve: (address) => resolveLink(path, address) });

function keep(tree: MarkdownTree, wanted: (title: string) => boolean): MarkdownTree {
  const groups = groupSections(tree.children).filter(({ heading }) => wanted(heading?.label ?? ''));
  return {
    ...tree,
    children: groups.flatMap(({ heading, children }) =>
      heading ? [heading, ...children] : children,
    ),
    sections: tree.sections.filter(({ label }) => wanted(label)),
  };
}

export function onlySections(tree: MarkdownTree, titles: readonly string[]): MarkdownTree {
  const found = tree.sections.map(({ label }) => label);
  const missing = titles.filter((title) => !found.includes(title));
  if (missing.length > 0) throw new Error(`The text has no section: ${missing.join(', ')}`);
  return keep(tree, (title) => titles.includes(title));
}

export const withoutSections = (tree: MarkdownTree, titles: readonly string[]): MarkdownTree =>
  keep(tree, (title) => !titles.includes(title));
