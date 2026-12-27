import { needs } from '../content/needs.ts';
import { exists, isFolder, names, readJson } from './files.ts';
import { type Purpose, frontMatter, splitPurpose } from './front-matter.ts';

interface Marketplace {
  name: string;
  description: string;
  plugins: { name: string; source: string; description: string; version: string }[];
}

interface Manifest {
  dependencies?: string[];
}

interface HookFile {
  hooks: Record<string, { matcher?: string; hooks: { command: string }[] }[]>;
}

export interface Skill extends Purpose {
  name: string;
  plugin: string;
  command: string;
  readme: string;
  address: string;
}

export interface Agent extends Purpose {
  name: string;
  plugin: string;
  model: string;
  file: string;
}

export interface Hook {
  moment: string;
  tools: string;
  script: string;
  file: string;
}

export interface Plugin {
  name: string;
  need: string;
  description: string;
  version: string;
  address: string;
  readme: string;
  install: string;
  dependencies: string[];
  skills: Skill[];
  agents: Agent[];
  hooks: Hook[];
}

const MOMENTS: Record<string, string> = {
  SessionStart: 'A session starts',
  UserPromptSubmit: 'You send a prompt',
  PreToolUse: 'Before a tool runs',
  PostToolUse: 'After a tool runs',
  Stop: 'Claude ends its turn',
};

const marketplace = readJson<Marketplace>('.claude-plugin/marketplace.json');

function skillsOf(plugin: string, folder: string): Skill[] {
  return names(`${folder}/skills`)
    .filter((name) => exists(`${folder}/skills/${name}/SKILL.md`))
    .map((name) => {
      const path = `${folder}/skills/${name}/SKILL.md`;
      return {
        ...splitPurpose(frontMatter(path)('description'), path),
        name,
        plugin,
        command: `/${plugin}:${name}`,
        readme: `${folder}/skills/${name}/README.md`,
        address: `/plugins/${plugin}/${name}/`,
      };
    });
}

function agentsOf(plugin: string, folder: string): Agent[] {
  return names(`${folder}/agents`)
    .filter((name) => name.endsWith('.md'))
    .map((name) => {
      const file = `${folder}/agents/${name}`;
      const value = frontMatter(file);
      return {
        ...splitPurpose(value('description'), file),
        name: value('name'),
        plugin,
        model: value('model') === 'inherit' ? 'session model' : value('model'),
        file,
      };
    });
}

function hooksOf(folder: string): Hook[] {
  const path = `${folder}/hooks/hooks.json`;
  if (!exists(path)) return [];
  return Object.entries(readJson<HookFile>(path).hooks).flatMap(([event, groups]) => {
    const moment = MOMENTS[event];
    if (!moment) throw new Error(`${path}: the site has no words for the event ${event}`);
    return groups.flatMap((group) =>
      group.hooks.map(({ command }) => {
        const script = /scripts\/([\w-]+\.py)/.exec(command)?.[1];
        if (!script) throw new Error(`${path}: a hook of ${event} names no script`);
        const tools = group.matcher?.replaceAll('|', ', ').replace('mcp__.*', 'MCP tools');
        return { moment, tools: tools ?? 'No tool', script, file: `${folder}/scripts/${script}` };
      }),
    );
  });
}

function pluginOf({ name, source, description, version }: Marketplace['plugins'][number]): Plugin {
  const folder = source.replace(/^\.\//, '');
  const need = needs[name];
  if (!isFolder(folder)) throw new Error(`marketplace.json: ${name} has no folder ${folder}`);
  if (!need) throw new Error(`src/content/needs.ts: ${name} has no need`);
  return {
    name,
    need,
    description,
    version,
    address: `/plugins/${name}/`,
    readme: `${folder}/README.md`,
    install: `claude plugin install ${name}@${marketplace.name} --scope project`,
    dependencies: readJson<Manifest>(`${folder}/.claude-plugin/plugin.json`).dependencies ?? [],
    skills: skillsOf(name, folder),
    agents: agentsOf(name, folder),
    hooks: hooksOf(folder),
  };
}

export const marketplaceName = marketplace.name;
export const marketplaceDescription = marketplace.description;
export const plugins: Plugin[] = marketplace.plugins.map(pluginOf);
export const skills: Skill[] = plugins.flatMap((plugin) => plugin.skills);
export const agents: Agent[] = plugins.flatMap((plugin) => plugin.agents);

export const count = (total: number, one: string): string =>
  `${total} ${one}${total === 1 ? '' : 's'}`;
