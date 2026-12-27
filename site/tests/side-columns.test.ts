import assert from 'node:assert/strict';
import { test } from 'node:test';
import { afterClick, afterDrag, afterKey } from '../src/components/side-columns.ts';

test('an arrow key moves the edge of a sidebar in the direction of the arrow', () => {
  assert.equal(afterKey('left', 'ArrowRight', 50), 55);
  assert.equal(afterKey('left', 'ArrowLeft', 50), 45);
  assert.equal(afterKey('right', 'ArrowRight', 50), 45);
  assert.equal(afterKey('right', 'ArrowLeft', 50), 55);
});

test('a key stops at the smallest and the largest width', () => {
  assert.equal(afterKey('left', 'ArrowRight', 98), 100);
  assert.equal(afterKey('left', 'ArrowLeft', 2), 0);
  assert.equal(afterKey('right', 'Home', 50), 0);
  assert.equal(afterKey('right', 'End', 50), 100);
});

test('a key that is not for the edge changes nothing', () => {
  assert.equal(afterKey('left', 'a', 50), undefined);
});

test('a drag moves the edge with the pointer and stops at the limits', () => {
  assert.equal(afterDrag('left', 50, 20, 200), 45);
  assert.equal(afterDrag('right', 50, 45, 200), 20);
  assert.equal(afterDrag('left', 999, 20, 200), 100);
  assert.equal(afterDrag('left', -999, 20, 200), 0);
  assert.equal(afterDrag('left', 50, 20, 0), 20);
});

test('a click on the edge gives the next width, then the smallest one', () => {
  assert.deepEqual([0, 35, 50, 100].map(afterClick), [50, 50, 100, 0]);
});
