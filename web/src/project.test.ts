import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { deflateSync, strToU8, unzipSync, zipSync } from 'fflate';
import { frameAt, initialEditor, readProject, saveProject, validateEditor, validateSurface, withMotion, type Manifest, type Surface } from './project';
import { MaskFrames } from './masks';
import { validCorners } from './author';

const mathematicalManifest: Manifest = {
  version: 1, width: 100, height: 100, fps: 25, frame_count: 2,
  reference_frame: 0, source: 'source.mp4', surface: 'surface.json',
};
const mathematicalTriangle = (): Surface => ({
  vertices: [[[0, 0], [100, 0], [0, 100]], [[1, 1], [101, 1], [1, 101]]],
  uv: [[0, 0], [1, 0], [0, 1]], triangles: [[0, 1, 2]], confidence: [[1, 1, 1], [.9, .8, .7]],
});

test('validates triangle mathematics independently of video decoding or tracking quality', () => {
  validateSurface(mathematicalManifest, mathematicalTriangle());
});

test('rejects mismatched frame counts and non-finite tracked positions', () => {
  const surface = mathematicalTriangle();
  assert.throws(() => validateSurface({ ...mathematicalManifest, frame_count: 3 }, surface), /tracked frame count/);
  surface.vertices[1][2][0] = Infinity;
  assert.throws(() => validateSurface(mathematicalManifest, surface), /finite X\/Y/);
});

test('rejects triangle indices outside the mesh and missing confidence values', () => {
  const surface = mathematicalTriangle();
  surface.triangles[0][2] = 3;
  assert.throws(() => validateSurface(mathematicalManifest, surface), /invalid vertex index/);
  surface.triangles = [[0, 1, 2]];
  surface.confidence[1].pop();
  assert.throws(() => validateSurface(mathematicalManifest, surface), /confidence value/);
});

test('clamps frame selection to the available tracked frames', () => {
  assert.equal(frameAt(-1, mathematicalManifest), 0);
  assert.equal(frameAt(.039, mathematicalManifest), 0);
  assert.equal(frameAt(.04, mathematicalManifest), 1);
  assert.equal(frameAt(500, mathematicalManifest), 1);
});

test('rejects invalid saved transforms, colors and null JSON', () => {
  assert.deepEqual(validateEditor(initialEditor()), initialEditor());
  const invalidScale = initialEditor(); invalidScale.layers[0].scale = -1;
  const invalidColor = initialEditor(); invalidColor.layers[0].color = 'red';
  assert.throws(() => validateEditor(invalidScale), /transform/);
  assert.throws(() => validateEditor(invalidColor), /hex color/);
  assert.throws(() => validateEditor(null as unknown as ReturnType<typeof initialEditor>), /JSON object/);
});

test('reports missing project files before attempting video playback', () => {
  assert.throws(() => readProject(zipSync({ 'readme.txt': strToU8('not a surface project') })), /missing manifest.json/);
  assert.throws(() => readProject(zipSync({ 'manifest.json': strToU8(JSON.stringify(mathematicalManifest)) })), /missing the source video/);
  assert.throws(() => readProject(zipSync({ 'manifest.json': strToU8('null') })), /JSON object/);
});

test('mask cache selects exact frame pixels across forward playback and backward seeking', () => {
  const first = new Uint8Array([0, 64, 128, 255]);
  const second = new Uint8Array([255, 128, 64, 0]);
  const frames = new MaskFrames(2, 2, [deflateSync(first), deflateSync(second)]);
  assert.deepEqual(frames.at(0), first);
  assert.deepEqual(frames.at(1), second);
  assert.deepEqual(frames.at(0), first);
  assert.throws(() => frames.at(2), /outside the project/);
  assert.throws(() => new MaskFrames(3, 2, [deflateSync(first)]).at(0), /pixel count/);
});

test('surface selection accepts a convex quad and rejects crossed or collapsed corners', () => {
  assert.equal(validCorners([[10, 10], [90, 15], [80, 90], [15, 85]]), true);
  assert.equal(validCorners([[10, 10], [80, 90], [90, 15], [15, 85]]), false);
  assert.equal(validCorners([[10, 10], [15, 85], [80, 90], [90, 15]]), false);
  assert.equal(validCorners([[0, 0], [1, 1], [2, 2], [3, 3]]), false);
  assert.equal(validCorners([[0, 0], [10, 0], [10, 10]]), false);
});

const actualProject = process.env.CLINGFRAME_TEST_PROJECT || new URL('../public/examples/cloth.clingframe', import.meta.url);
test('actual tracked project survives an editable ZIP save and reopen with every source byte preserved', () => {
  const project = readProject(new Uint8Array(readFileSync(actualProject!)));
  const editor = structuredClone(project.editor);
  Object.assign(editor.layers[0], { text: 'Saved and reopened', rotation: 23, opacity: .73 });
  const reopened = readProject(saveProject(project, editor, project.assets));
  assert.deepEqual(reopened.manifest, project.manifest);
  assert.deepEqual(reopened.surface, project.surface);
  assert.deepEqual(reopened.editor, editor);
  for (const path of Object.keys(project.files).filter(path => !['editor.json', 'asset.png'].includes(path))) {
    assert.deepEqual(reopened.files[path], project.files[path], `${path} changed during project save`);
  }
});

test('actual motion corrections save as standard geometry, reopen once, and clear back to original tracking', () => {
  const original = readProject(new Uint8Array(readFileSync(actualProject!)));
  const frame = Math.floor(original.manifest.frame_count / 2), vertex = Math.floor(original.surface.uv.length / 2);
  const corrections = [{ frame, vertex, dx: 1.25, dy: -.5 }];
  const corrected = withMotion(original, corrections);
  assert.equal(corrected.surface.vertices[frame][vertex][0], original.surface.vertices[frame][vertex][0] + 1.25);
  const saved = saveProject(corrected, corrected.editor);
  const reopened = readProject(saved);
  assert.deepEqual(reopened.surface, corrected.surface);
  assert.deepEqual(reopened.originalSurface, original.surface);
  assert.deepEqual(reopened.files['surface.original.json'], original.files[original.manifest.surface]);
  assert.deepEqual(withMotion(reopened, corrections).surface, corrected.surface);
  const restored = readProject(saveProject(withMotion(reopened, []), reopened.editor));
  assert.deepEqual(restored.surface, original.surface);
  assert.deepEqual(restored.files[original.manifest.surface], original.files[original.manifest.surface]);
  assert.equal(restored.files['motion.json'], undefined);
  assert.deepEqual(reopened.files[original.manifest.source], original.files[original.manifest.source]);
  const tamperedFiles = unzipSync(saved);
  const tamperedSurface = structuredClone(corrected.surface);
  tamperedSurface.vertices[frame][vertex][0] += .2;
  tamperedFiles[original.manifest.surface] = strToU8(JSON.stringify(tamperedSurface));
  assert.throws(() => readProject(zipSync(tamperedFiles)), /corrections do not match/);
});

const actualMasks = process.env.CLINGFRAME_TEST_MASKS;
test('actual decoded model masks retain their pixel values through indexed cache access', { skip: !actualMasks && 'Set CLINGFRAME_TEST_MASKS to the check-media.py output directory.' }, () => {
  const report = JSON.parse(readFileSync(join(actualMasks!, 'media.json'), 'utf8')) as { width: number; height: number; frame_count: number; masks: { file: string; sum: number; min: number; max: number }[] };
  assert.equal(report.masks.length, report.frame_count);
  const cache = new MaskFrames(report.width, report.height, report.masks.map(mask => new Uint8Array(readFileSync(join(actualMasks!, mask.file)))));
  for (const frame of [0, report.frame_count - 1, Math.floor(report.frame_count / 2), 0]) {
    const pixels = cache.at(frame);
    assert.equal(pixels.reduce((sum, value) => sum + value, 0), report.masks[frame].sum);
    assert.equal(pixels.length, report.width * report.height);
  }
});
