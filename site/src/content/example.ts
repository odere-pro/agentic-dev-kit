import { marketplaceName, plugins } from '../catalog/catalog.ts';
import { repo } from '../site.ts';

const found = plugins.find(({ name }) => name === 'house-rules');
const skill = found?.skills.find(({ name }) => name === 'verify');
if (!found || !skill) throw new Error('example.ts: the example skill is not in the marketplace');

export const example = found;
export const exampleSkill = skill;
export const exampleId = `${found.name}@${marketplaceName}`;
export const teamSettings = JSON.stringify(
  {
    extraKnownMarketplaces: { [marketplaceName]: { source: { source: 'github', repo } } },
    enabledPlugins: { [exampleId]: true },
  },
  null,
  2,
);
