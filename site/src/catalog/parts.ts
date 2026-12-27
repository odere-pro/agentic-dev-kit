import { type Plugin, plugins } from './catalog.ts';

export interface Place {
  id: string;
  label: string;
}

export interface GuidePart extends Place {
  number: string;
  sections: Place[];
}

type Outline = [id: string, label: string, sections: Record<string, string>];

const before: Outline[] = [
  [
    'overview',
    'Overview',
    {
      add: 'Add the marketplace to Claude Code',
      about: 'What this is',
      words: 'Four words to know',
      pick: 'Pick a plugin by what you need',
    },
  ],
  [
    'start',
    'Get started',
    {
      before: 'Before you start',
      add: '1. Add the marketplace',
      install: '2. Install a plugin',
      use: '3. Start a skill',
      share: '4. Share it with your team',
    },
  ],
];

const after: Outline[] = [
  [
    'settings',
    'Settings',
    { file: 'Where the settings go', first: 'The settings to change first', all: 'All settings' },
  ],
  [
    'update',
    'Update and fix',
    {
      get: 'Update a plugin',
      remove: 'Remove a plugin',
      problems: 'If something does not work',
      changes: 'What changed',
    },
  ],
];

const outlineOf = ({ name, skills, agents, hooks }: Plugin): Outline => [
  name,
  name,
  {
    install: 'Install',
    use: 'Use it',
    ...(skills.length > 0 && { skills: 'Skills' }),
    ...(agents.length > 0 && { agents: 'Agents' }),
    ...(hooks.length > 0 && { hooks: 'Hooks' }),
    more: 'More',
  },
];

export const parts: GuidePart[] = [...before, ...plugins.map(outlineOf), ...after].map(
  ([id, label, sections], index) => ({
    id,
    label,
    number: String(index + 1),
    sections: Object.entries(sections).map(([name, title]) => ({
      id: `${id}-${name}`,
      label: title,
    })),
  }),
);

export function partAt(id: string): GuidePart {
  const part = parts.find((one) => one.id === id);
  if (!part) throw new Error(`src/catalog/parts.ts: no part ${id}`);
  return part;
}

export function sectionAt(id: string): Place {
  const section = parts.flatMap(({ sections }) => sections).find((one) => one.id === id);
  if (!section) throw new Error(`src/catalog/parts.ts: no section ${id}`);
  return section;
}
