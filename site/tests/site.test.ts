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
const folderOf = (source: string) => source.replace(/^\.\//, '');
const listed = (folder: string) => (existsSync(folder) ? readdirSync(folder) : []);
const skills = marketplace.plugins.flatMap(({ name, source }) =>
  listed(`../${folderOf(source)}/skills`)
    .filter((skill) => existsSync(`../${folderOf(source)}/skills/${skill}/SKILL.md`))
    .map((skill) => ({
      plugin: name,
      name: skill,
      file: `${folderOf(source)}/skills/${skill}/README.md`,
    })),
);
const agents = marketplace.plugins.flatMap(({ name, source }) =>
  listed(`../${folderOf(source)}/agents`)
    .filter((file) => file.endsWith('.md'))
    .map((file) => ({
      plugin: name,
      name: file.replace(/\.md$/, ''),
      file: `${folderOf(source)}/agents/${file}`,
    })),
);
const stepsOf = (source: string) => {
  const readme = readFileSync(`../${folderOf(source)}/README.md`, 'utf8');
  return /^## Use it\n(.*?)^## /ms.exec(readme)?.[1] ?? '';
};

const files = globSync('dist/**/*.html').sort();
const html = new Map(files.map((file) => [file, readFileSync(file, 'utf8')]));
const guide = html.get('dist/index.html') ?? '';
const parts = guide
  .split(/(?=<section[^>]*\sdata-part=")/)
  .slice(1)
  .map((text) => ({
    id: /\sid="([^"]+)"/.exec(text)?.[1] ?? '',
    number: /\sdata-part="([^"]+)"/.exec(text)?.[1] ?? '',
    text: text.split('</main>')[0] ?? '',
  }));
const partAt = (id: string) => {
  const part = parts.find((one) => one.id === id);
  assert.ok(part, `the guide has no part ${id}`);
  return part;
};
const sectionAt = (part: string, name: string) => {
  const id = `${part}-${name}`;
  const text = partAt(part)
    .text.split(/(?=<section[^>]*\sdata-section)/)
    .find((one) => one.slice(0, one.indexOf('>')).includes(`id="${id}"`));
  assert.ok(text, `the guide has no section ${id}`);
  return text;
};
const rowAt = (id: string) => {
  const row = new RegExp(`<tr[^>]*\\sid="${id}".*?</tr>`, 's').exec(guide)?.[0];
  assert.ok(row, `the guide has no row ${id}`);
  return row;
};
const plain = (text: string) =>
  text
    .replace(/<(script|style)[\s>].*?<\/\1>/gs, ' ')
    .replace(/<[^>]+>/g, ' ')
    .replace(/&#?\w+;/g, ' ');
const addressOf = (file: string) =>
  `${base}${file.replace(/^dist/, '').replace(/index\.html$/, '')}`;

test('the repo has plugins, skills and agents to show', () => {
  assert.ok(marketplace.plugins.length > 0);
  assert.ok(skills.length > 0);
  assert.ok(agents.length > 0);
});

test('the site is 1 guide, and 1 page for a wrong address', () => {
  assert.deepEqual(files, ['dist/404.html', 'dist/index.html']);
});

test('each page has 1 h1, and only the guide has a canonical address', () => {
  assert.ok(files.length > 0, 'run make site-check, which builds the site first');
  for (const [file, text] of html) {
    assert.equal(text.match(/<h1[\s>]/g)?.length, 1, file);
    const canonical = `rel="canonical" href="${origin}${addressOf(file)}"`;
    assert.equal(text.includes(canonical), !file.endsWith('404.html'), file);
  }
});

test('each id is on a page 1 time', () => {
  for (const [file, text] of html) {
    const ids = [...text.matchAll(/<[^>]+\sid="([^"]+)"/g)].map(([, id]) => id);
    const repeated = ids.filter((id, index) => ids.indexOf(id) !== index);
    assert.deepEqual(repeated, [], file);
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

test('the sidebar lists each part in the order of the page', () => {
  const nav = /<nav[^>]*class="ui-part-nav".*?<\/nav>/s.exec(guide)?.[0] ?? '';
  const places = [...nav.matchAll(/href="#([^"]+)"/g)].map(([, id]) => id);
  const plugins = marketplace.plugins.map(({ name }) => name);
  assert.deepEqual(places, ['overview', 'start', ...plugins, 'settings', 'update']);
  assert.deepEqual(
    parts.map(({ id }) => id),
    places,
  );
});

test('each sidebar has a button that hides it and an edge that changes its width', () => {
  for (const side of ['left', 'right']) {
    const toggle = new RegExp(`<button[^>]*data-column-toggle="${side}"[^>]*>`).exec(guide)?.[0];
    const edge = new RegExp(`<div[^>]*data-column-edge="${side}"[^>]*>`).exec(guide)?.[0];
    assert.match(toggle ?? '', new RegExp(`aria-label="Show the ${side} sidebar"`));
    assert.match(toggle ?? '', /aria-expanded="true"/);
    assert.match(edge ?? '', new RegExp(`aria-label="Width of the ${side} sidebar"`));
    assert.match(edge ?? '', /role="separator"[^>]*tabindex="0"/);
  }
});

test('the outline of each part lists its sections', () => {
  assert.ok(parts.length > 0);
  for (const { id, number, text } of parts) {
    const toc = new RegExp(`<nav[^>]*data-toc="${number}".*?</nav>`, 's').exec(guide)?.[0] ?? '';
    const places = [...toc.matchAll(/href="#([^"]+)"/g)].map(([, place]) => place);
    const sections = [...text.matchAll(/<section[^>]*data-section[^>]*>/g)].map(
      ([tag]) => /\sid="([^"]+)"/.exec(tag)?.[1],
    );
    assert.ok(sections.length > 1, `${id} has no sections`);
    assert.deepEqual(places, sections, id);
  }
});

test('the reading time of each part comes from its words', () => {
  assert.ok(parts.length > 0);
  for (const { id, text } of parts) {
    const label = new RegExp(`href="#${id}"[^>]*>([^<]* min)<`).exec(guide)?.[1] ?? '';
    const minutes = Number(/· (\d+) min$/.exec(label)?.[1]);
    const words = plain(text).match(/[\p{L}\p{N}]\S*/gu)?.length ?? 0;
    assert.ok(minutes >= 1, `${id} has no reading time: ${label}`);
    assert.ok(Math.abs(minutes - words / 200) <= 1, `${id}: ${minutes} min for ${words} words`);
  }
});

test('the guide starts with the large title and the command that adds the marketplace', () => {
  const landing = partAt('overview').text;
  const title = /<header[^>]*class="ui-page-title".*?<\/header>/s.exec(landing)?.[0] ?? '';
  assert.match(title, new RegExp(`<h1[^>]*>${marketplace.name}</h1>`));
  assert.ok(landing.indexOf(title) < landing.indexOf('data-section'));
  assert.ok(sectionAt('overview', 'add').includes(`claude plugin marketplace add ${repo}`));
});

test('the overview links to each plugin, and the first step adds the marketplace', () => {
  const overview = partAt('overview').text;
  for (const { name } of marketplace.plugins) {
    assert.ok(overview.includes(`href="#${name}"`), name);
  }
  assert.ok(sectionAt('start', 'add').includes(`claude plugin marketplace add ${repo}`));
});

test('each plugin part gives its version, its install command and the steps to use it', () => {
  for (const { name, source, version } of marketplace.plugins) {
    const install = `claude plugin install ${name}@${marketplace.name} --scope project`;
    const steps = stepsOf(source).match(/^\d\. /gm)?.length ?? 0;
    assert.ok(partAt(name).text.includes(version), `${name} shows no version ${version}`);
    assert.ok(sectionAt(name, 'install').includes(install), name);
    assert.ok(steps >= 3, `the README of ${name} has no steps`);
    assert.equal(sectionAt(name, 'use').match(/<li[\s>]/g)?.length, steps, name);
  }
});

test('each command in the steps starts a skill that exists', () => {
  const known = skills.map(({ plugin, name }) => `/${plugin}:${name}`);
  const used = marketplace.plugins.flatMap(({ source }) =>
    [...stepsOf(source).matchAll(/^\s*(\/[\w-]+:[\w-]+)/gm)].map(([, command = '']) => command),
  );
  assert.ok(used.length > 0);
  assert.deepEqual(
    used.filter((command) => !known.includes(command)),
    [],
  );
});

test('each skill and each agent has a row with a link to its file', () => {
  for (const { plugin, name, file } of [...skills, ...agents]) {
    const row = rowAt(`${plugin}-${name}`);
    assert.ok(row.includes(`/blob/main/${file}"`), `${plugin}:${name}`);
    assert.ok(plain(row).includes(name), `${plugin}:${name}`);
  }
});

test('the name in a row stays on 1 line', () => {
  const styles = [guide, ...globSync('dist/**/*.css').map((file) => readFileSync(file, 'utf8'))];
  assert.match(styles.join('\n'), /\.rows th\b[^{}]*\{[^}]*white-space:\s*nowrap/);
  for (const { plugin, name } of skills) {
    assert.match(rowAt(`${plugin}-${name}`), /<th[^>]*scope="row"/);
  }
});

test('no page joins a word to the link or the code after it', () => {
  for (const [file, text] of html) {
    const joined = text.match(/[\w.,:;]<(?:a|code)[\s>].{0,60}/g) ?? [];
    assert.deepEqual(joined, [], file);
  }
});
