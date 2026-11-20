import assert from 'node:assert/strict';
import test from 'node:test';
import { readFileSync } from 'node:fs';
import { strFromU8, unzipSync } from 'fflate';
import type { Surface } from './project';
import { applyMotion, previewMotionFrame } from './motion-math';

function square(): Surface {
  return { vertices: Array.from({length: 7}, () => [[0, 0], [100, 0], [100, 100], [0, 100]]), uv: [[0, 0], [1, 0], [1, 1], [0, 1]], triangles: [[0, 1, 2], [0, 2, 3]], confidence: Array.from({length: 7}, () => [1, 1, 1, 1]) };
}
test('zero corrections preserve input, reference constraint and temporal interpolation', () => {
  const base = square(), original = structuredClone(base);
  assert.deepEqual(applyMotion(base, 2, []), base);
  const keys = [{frame: 0, vertex: 0, dx: 4, dy: 2}, {frame: 4, vertex: 0, dx: 8, dy: 4}];
  const result = applyMotion(base, 2, keys);
  assert.deepEqual(result.vertices[2], base.vertices[2]);
  assert.deepEqual(result.vertices[1][0], [2, 1]);
  assert.deepEqual(result.vertices[3][0], [4, 2]);
  assert.deepEqual(result.vertices[6][0], [8, 4]);
  assert.deepEqual(previewMotionFrame(base, 2, keys, 3), result.vertices[3]);
  assert.deepEqual(base, original);
});
test('invalid corrections and flipped geometry fail at their source', () => {
  const base = square();
  const key = {frame: 3, vertex: 0, dx: 1, dy: 0};
  assert.throws(() => applyMotion(base, 2, [key, key]), /Duplicate/);
  assert.throws(() => applyMotion(base, 2, [{...key, frame: 2}]), /reference frame/);
  assert.throws(() => applyMotion(base, 2, [{...key, vertex: 4}]), /invalid/);
  assert.throws(() => applyMotion(base, 2, [{...key, dx: NaN}]), /invalid/);
  assert.throws(() => applyMotion(base, 2, [{...key, dx: 200}]), /frame 3, triangle 0/);
  assert.throws(() => previewMotionFrame(base, 2, [], 7), /range/);
});
test('real TAP model bundle: exact anchors, zero anchors, unchanged reference and positive geometry', () => {
  const files = unzipSync(readFileSync(process.env.CLINGFRAME_TEST_PROJECT || new URL('../public/examples/cloth.clingframe', import.meta.url)));
  const manifest = JSON.parse(strFromU8(files['manifest.json']));
  const base: Surface = JSON.parse(strFromU8(files[manifest.surface]));
  const keys = [{frame: 45, vertex: 31, dx: 3, dy: -2}, {frame: 45, vertex: 24, dx: 0, dy: 0}, {frame: 61, vertex: 27, dx: -2, dy: 1}];
  const result = applyMotion(base, manifest.reference_frame, keys);
  assert.deepEqual(result.vertices[manifest.reference_frame], base.vertices[manifest.reference_frame]);
  for (const key of keys) {
    assert.ok(Math.abs(result.vertices[key.frame][key.vertex][0] - base.vertices[key.frame][key.vertex][0] - key.dx) < 1e-6);
    assert.ok(Math.abs(result.vertices[key.frame][key.vertex][1] - base.vertices[key.frame][key.vertex][1] - key.dy) < 1e-6);
  }
  assert.deepEqual(applyMotion(base, 0, []), base);
  assert.throws(() => applyMotion(base, 0, Array.from({length: 33}, (_, vertex) => ({frame: 1, vertex, dx: 0, dy: 0}))), /32/);
  assert.throws(() => applyMotion(base, 0, [{frame: 61, vertex: 27, dx: 1000, dy: 1000}]), /frame \d+, triangle \d+/);
});
