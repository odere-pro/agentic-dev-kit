import assert from 'node:assert/strict';
import { test } from 'node:test';
import { bodyOf, documentAt, resolveLink, settingsOf } from '../src/catalog/documents.ts';
import { sentencesOf, splitPurpose } from '../src/catalog/front-matter.ts';
import { minutesOf } from '../src/catalog/minutes.ts';
import { github } from '../src/site.ts';

test('a link to a document of a plugin or a skill goes to its place in the guide', () => {
  const from = 'plugins/pii-guard/README.md';
  assert.equal(resolveLink(from, '../reg-check/README.md'), '#reg-check');
  assert.equal(resolveLink(from, 'skills/check-privacy/SKILL.md'), '#pii-guard-check-privacy');
});

test('a link to another file of the repo goes to GitHub', () => {
  assert.equal(resolveLink('README.md', 'LICENSE'), `${github}/blob/main/LICENSE`);
  assert.equal(resolveLink('README.md', 'docs/adr/'), `${github}/tree/main/docs/adr`);
});

test('a link to a file that is not there stops the build', () => {
  assert.throws(() => resolveLink('README.md', 'docs/none.md'), /no file at docs\/none\.md/);
  assert.throws(() => resolveLink('README.md', '../outside.md'), /no file at/);
});

test('a section comes without its heading, and a missing section stops the build', () => {
  const readme = documentAt('plugins/pii-guard/README.md');
  assert.deepEqual(
    bodyOf(readme, 'Use it').children.map(({ type }) => type),
    ['list'],
  );
  assert.throws(() => bodyOf(readme, 'No such section'), /No such section/);
});

test('a setting comes from the README, and a missing setting stops the build', () => {
  const [mode] = settingsOf([['[team]', 'mode']]);
  assert.equal(mode?.table, '[team]');
  assert.equal(mode?.key, '`mode`');
  assert.equal(mode?.value, '`team`');
  assert.match(mode?.meaning ?? '', /`solo`/);
  assert.throws(() => settingsOf([['[team]', 'none']]), /\[team\] none/);
});

test('a description splits into what the skill does and when to use it', () => {
  assert.deepEqual(splitPurpose('Checks a page. It is quick. Use when a page is new.', 'a.md'), {
    summary: 'Checks a page. It is quick.',
    when: 'Use when a page is new.',
  });
  assert.throws(() => splitPurpose('Checks a page.', 'a.md'), /a\.md/);
});

test('a summary splits into its sentences', () => {
  assert.deepEqual(sentencesOf('Checks v1.2 of a page. For `a: b` only. Not for apps.'), [
    'Checks v1.2 of a page.',
    'For `a: b` only.',
    'Not for apps.',
  ]);
  assert.deepEqual(sentencesOf(''), []);
});

test('the reading time counts words and not tags, and is 1 minute or more', () => {
  const part = (number: string, words: number) =>
    `<section class="a" data-part="${number}"><p>${'<b>word</b> '.repeat(words)}</p></section>`;
  const script = `<script>${'word '.repeat(900)}</script>`;
  assert.deepEqual(
    [...minutesOf(`${part('1', 3)}${part('2', 610)}${script}`)],
    [
      ['1', 1],
      ['2', 3],
    ],
  );
  assert.deepEqual([...minutesOf('<p>No part</p>')], []);
});
