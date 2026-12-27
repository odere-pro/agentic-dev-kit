import { parseMarkdown } from '@odere-pro/ui-components-kit-markdown';
import { read } from './files.ts';

const LINE = /^([a-z][\w-]*):\s*(.*)$/;

export function frontMatter(path: string): (key: string) => string {
  const values = new Map<string, string>();
  for (const line of parseMarkdown(read(path)).frontMatter.split('\n')) {
    const [, key, value] = LINE.exec(line) ?? [];
    if (key && value) values.set(key, value.startsWith('"') ? String(JSON.parse(value)) : value);
  }
  return (key) => {
    const value = values.get(key);
    if (!value) throw new Error(`${path}: the front matter has no "${key}"`);
    return value;
  };
}

export interface Purpose {
  summary: string;
  when: string;
}

export const sentencesOf = (text: string): string[] => text.split(/(?<=[.!?]) +/).filter(Boolean);

export function splitPurpose(description: string, path: string): Purpose {
  const start = description.search(/(?<=\. )Use /);
  if (start < 0) throw new Error(`${path}: the description has no sentence that starts with "Use"`);
  return { summary: description.slice(0, start).trim(), when: description.slice(start).trim() };
}
