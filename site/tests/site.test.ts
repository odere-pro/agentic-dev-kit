import assert from 'node:assert/strict';
import { existsSync, globSync, readFileSync, readdirSync } from 'node:fs';
import { test } from 'node:test';
import { base, origin, repo } from '../src/site.ts';

interface Marketplace {
  name: string;
  plugins: { name: string; source: string; version: string }[];
}

const marketplace = JSON.parse(
  readFileSync('../.claude-plugin/marketplace.json', 'utf8'),
) as Marketplace;
const folderOf = (source: string) => `../${source.replace(/^\.\//, '')}`;
const listed = (folder: string) => (existsSync(folder) ? readdirSync(folder) : []);
const skills = marketplace.plugins.flatMap(({ name, source }) =>
  listed(`${folderOf(source)}/skills`)
    .filter((skill) => existsSync(`${folderOf(source)}/skills/${skill}/SKILL.md`))
    .map((skill) => ({ plugin: name, skill })),
);
const agents = marketplace.plugins.flatMap(({ name, source }) =>
  listed(`${folderOf(source)}/agents`)
    .filter((file) => file.endsWith('.md'))
    .map((file) => ({ plugin: name, agent: file.replace(/\.md$/, '') })),
);

const files = globSync('dist/**/*.html').sort();
const html = new Map(files.map((file) => [file, readFileSync(file, 'utf8')]));
const page = (address: string) => {
  const text = html.get(`dist${address}index.html`);
  assert.ok(text, `${address} has no page`);
  return text;
};
const addressOf = (file: string) =>
  `${base}${file.replace(/^dist/, '').replace(/index\.html$/, '')}`;

test('the repo has plugins, skills and agents to show', () => {
  assert.ok(marketplace.plugins.length > 0);
  assert.ok(skills.length > 0);
  assert.ok(agents.length > 0);
});

test('each page has 1 h1 and its canonical address', () => {
  assert.ok(files.length > 0, 'run make site-check, which builds the site first');
  for (const [file, text] of html) {
    assert.equal(text.match(/<h1[\s>]/g)?.length, 1, file);
    const canonical = `rel="canonical" href="${origin}${addressOf(file)}"`;
    assert.equal(text.includes(canonical), !file.endsWith('404.html'), file);
  }
});

test('each link inside the site goes to a page and a place that exist', () => {
  for (const [file, text] of html) {
    const links = [...text.matchAll(/(?:href|src)="([/#][^"]*)"/g)].map(([, href = '']) => href);
    assert.ok(links.length > 0, file);
    for (const link of links) {
      const url = new URL(link, `http://localhost${addressOf(file)}`);
      assert.ok(url.pathname.startsWith(`${base}/`), `${file}: ${link} leaves the site`);
      const path = `dist${url.pathname.slice(base.length)}`;
      const target = path.endsWith('/') ? `${path}index.html` : path;
      assert.ok(existsSync(target), `${file}: ${link} has no page`);
      if (url.hash) {
        const id = decodeURIComponent(url.hash.slice(1));
        assert.ok(html.get(target)?.includes(`id="${id}"`), `${file}: ${link} has no target`);
      }
    }
  }
});

test('each link to a file on GitHub names a file of the repo', () => {
  let found = 0;
  for (const [file, text] of html) {
    for (const [, path = ''] of text.matchAll(/\/(?:blob|tree)\/main\/([^"#]+)/g)) {
      found += 1;
      assert.ok(existsSync(`../${path}`), `${file}: ${path} is not in the repo`);
    }
  }
  assert.ok(found > 0);
});

test('the home page gives the add command and links to each plugin', () => {
  const home = page('/');
  assert.ok(home.includes(`claude plugin marketplace add ${repo}`));
  for (const { name } of marketplace.plugins) {
    assert.ok(home.includes(`href="${base}/plugins/${name}/"`), name);
  }
});

test('each plugin page gives its version and its install command', () => {
  for (const { name, version } of marketplace.plugins) {
    const text = page(`/plugins/${name}/`);
    assert.ok(text.includes(version), `${name} shows no version ${version}`);
    assert.ok(
      text.includes(`claude plugin install ${name}@${marketplace.name} --scope project`),
      name,
    );
  }
});

test('each skill has a page with its command and a row in the list', () => {
  const list = page('/skills/');
  for (const { plugin, skill } of skills) {
    const address = `/plugins/${plugin}/${skill}/`;
    assert.ok(page(address).includes(`<code>/${plugin}:${skill}</code>`), address);
    assert.ok(list.includes(`href="${base}${address}"`), `${address} is not in the list`);
  }
});

test('each agent is on the page of its plugin', () => {
  for (const { plugin, agent } of agents) {
    assert.ok(page(`/plugins/${plugin}/`).includes(`/agents/${agent}.md"`), `${plugin}:${agent}`);
  }
});

test('no page joins a word to the link or the code after it', () => {
  for (const [file, text] of html) {
    const joined = text.match(/[\w.,:;]<(?:a|code)[\s>].{0,60}/g) ?? [];
    assert.deepEqual(joined, [], file);
  }
});
