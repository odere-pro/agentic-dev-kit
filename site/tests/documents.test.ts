import assert from 'node:assert/strict';
import { test } from 'node:test';
import { documentAt, onlySections, resolveLink } from '../src/catalog/documents.ts';
import { splitPurpose } from '../src/catalog/front-matter.ts';
import { base, github } from '../src/site.ts';

test('a link to a document that the site shows goes to its page', () => {
  const from = 'plugins/pii-guard/README.md';
  assert.equal(resolveLink(from, '../../README.md'), `${base}/settings/`);
  assert.equal(
    resolveLink(from, 'skills/check-privacy/SKILL.md'),
    `${base}/plugins/pii-guard/check-privacy/`,
  );
});

test('a link to another file of the repo goes to GitHub', () => {
  assert.equal(resolveLink('README.md', 'LICENSE'), `${github}/blob/main/LICENSE`);
  assert.equal(resolveLink('README.md', 'docs/adr/'), `${github}/tree/main/docs/adr`);
});

test('a link to a file that is not there stops the build', () => {
  assert.throws(() => resolveLink('README.md', 'docs/none.md'), /no file at docs\/none\.md/);
  assert.throws(() => resolveLink('README.md', '../outside.md'), /no file at/);
});

test('a section that left the README stops the build', () => {
  const readme = documentAt('README.md');
  assert.deepEqual(
    onlySections(readme, ['Settings']).sections.map(({ label }) => label),
    ['Settings'],
  );
  assert.throws(() => onlySections(readme, ['No such section']), /No such section/);
});

test('a description splits into what the skill does and when to use it', () => {
  assert.deepEqual(splitPurpose('Checks a page. It is quick. Use when a page is new.', 'a.md'), {
    summary: 'Checks a page. It is quick.',
    when: 'Use when a page is new.',
  });
  assert.throws(() => splitPurpose('Checks a page.', 'a.md'), /a\.md/);
});
