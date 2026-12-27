import { posix } from 'node:path';
import {
  type MarkdownTree,
  groupSections,
  parseMarkdown,
} from '@odere-pro/ui-components-kit-markdown';
import { github } from '../site.ts';
import { plugins, skills } from './catalog.ts';
import { exists, isFolder, read } from './files.ts';

export interface Setting {
  table: string;
  key: string;
  value: string;
  meaning: string;
}

const places = new Map<string, string>([
  ...plugins.map(({ readme, name }): [string, string] => [readme, name]),
  ...skills.flatMap(({ readme, id }): [string, string][] => [
    [readme, id],
    [readme.replace(/README\.md$/, 'SKILL.md'), id],
  ]),
]);

export const onGithub = (path: string): string =>
  `${github}/${isFolder(path) ? 'tree' : 'blob'}/main/${path}`;

export function resolveLink(from: string, address: string): string {
  const [target = '', place] = address.split('#');
  const path = posix.join(posix.dirname(from), target).replace(/\/$/, '');
  const id = places.get(path);
  if (id) return `#${id}`;
  if (path.startsWith('..') || !exists(path)) throw new Error(`${from}: no file at ${address}`);
  return `${onGithub(path)}${place ? `#${place}` : ''}`;
}

export const documentAt = (path: string): MarkdownTree =>
  parseMarkdown(read(path), { resolve: (address) => resolveLink(path, address) });

export function bodyOf(tree: MarkdownTree, title: string): MarkdownTree {
  const section = groupSections(tree.children).find(({ heading }) => heading?.label === title);
  if (!section) throw new Error(`${tree.title}: the text has no section "${title}"`);
  return { ...tree, headings: [], sections: [], ids: [], children: section.children };
}

type Cell = { children: { type: string; text?: string }[] };

const wordsOf = (cell: Cell | undefined): string =>
  (cell?.children ?? [])
    .map(({ type, text = '' }) => (type === 'code' ? `\`${text}\`` : text))
    .join('');

export function settingsOf(wanted: readonly (readonly [string, string])[]): Setting[] {
  const table = bodyOf(documentAt('README.md'), 'Settings').children.find(
    (node) => node.type === 'table',
  );
  const settings = (table?.rows ?? []).map((row) => ({
    table: row[0]?.text ?? '',
    keys: row[1]?.text ?? '',
    key: wordsOf(row[1]),
    value: wordsOf(row[2]),
    meaning: wordsOf(row[3]),
  }));
  return wanted.map(([name, keys]) => {
    const found = settings.find((one) => one.table === name && one.keys === keys);
    if (!found) throw new Error(`README.md: the settings have no ${name} ${keys}`);
    const { table: at, key, value, meaning } = found;
    return { table: at, key, value, meaning };
  });
}
