import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { strToU8, unzipSync, zipSync } from 'fflate';
import { initialEditor, initialLayer, readProject, saveProject, validateEditor, type EditorState } from './project';

// 使用真实模型项目和已通过 PyAV 解码的 768×768 RGBA 图像。
const projectBytes = readFileSync(process.env.CLINGFRAME_TEST_PROJECT || new URL('../public/examples/cloth.clingframe', import.meta.url));
const png = new Uint8Array(readFileSync(process.env.CLINGFRAME_TEST_PNG || new URL('../public/examples/design.png', import.meta.url)));
const artworkPath = 'assets/artwork.png';

function layeredEditor(): EditorState {
  return {
    version: 2,
    layers: [
      { ...initialLayer('caption'), name: 'Caption', text: 'Moving cloth', font: 'serif', color: '#123456', opacity: .7, scale: .6, x: .3, y: .7, rotation: -12 },
      { ...initialLayer('artwork', 'image'), name: 'Artwork', asset: artworkPath, opacity: .9, scale: .4, x: .6, y: .4, rotation: 23 },
    ],
    selectedLayer: 'artwork', blend: 'multiply', confidence: .42,
  };
}

test('real project preserves simultaneous text/image layers and original media', () => {
  const project = readProject(projectBytes);
  const editor = layeredEditor();
  const reopened = readProject(saveProject(project, editor, { [artworkPath]: png }));
  assert.deepEqual(reopened.editor, editor);
  assert.deepEqual(reopened.assets[artworkPath], png);
  assert.deepEqual(reopened.files[project.manifest.source], project.files[project.manifest.source]);
  assert.deepEqual(reopened.files[project.manifest.surface], project.files[project.manifest.surface]);
  if (project.manifest.occlusion) assert.deepEqual(reopened.files[project.manifest.occlusion], project.files[project.manifest.occlusion]);
  assert.deepEqual(reopened.surface, project.surface);
});

test('layer order, visibility and independent transforms survive repeated saves', () => {
  const project = readProject(saveProject(readProject(projectBytes), layeredEditor(), { [artworkPath]: png }));
  const caption = { ...project.editor.layers[0], visible: false };
  const artwork = { ...project.editor.layers[1], rotation: -35, x: .8, opacity: .25 };
  const editor: EditorState = { ...project.editor, layers: [artwork, caption], selectedLayer: 'caption' };
  const reopened = readProject(saveProject(project, editor));
  assert.deepEqual(reopened.editor, editor);
  assert.equal(reopened.editor.layers[1].rotation, -12);
  assert.equal(reopened.editor.layers[1].opacity, .7);
  assert.deepEqual(reopened.assets[artworkPath], png);
});

test('deleting an image layer removes its stored image while preserving remaining text', () => {
  const project = readProject(saveProject(readProject(projectBytes), layeredEditor(), { [artworkPath]: png }));
  const editor: EditorState = { ...project.editor, layers: [project.editor.layers[0]], selectedLayer: 'caption' };
  const saved = saveProject(project, editor);
  assert.equal(unzipSync(saved)[artworkPath], undefined);
  const reopened = readProject(saved);
  assert.deepEqual(reopened.assets, {});
  assert.deepEqual(reopened.editor, editor);
  const empty: EditorState = { ...editor, layers: [], selectedLayer: null };
  assert.deepEqual(readProject(saveProject(reopened, empty)).editor, empty);
});

function legacyEditor(kind: 'text' | 'image') {
  return { version: 1, kind, text: 'Legacy artwork', color: '#abcdef', background: '#102030', font: 'mono', opacity: .65, scale: 1.2, x: .2, y: .8, rotation: 17, blend: 'screen', confidence: .55 };
}

test('v1 text settings migrate to a selected visible v2 layer', () => {
  const legacy = legacyEditor('text');
  const migrated = validateEditor(legacy);
  assert.equal(migrated.version, 2);
  assert.equal(migrated.layers.length, 1);
  assert.equal(migrated.selectedLayer, migrated.layers[0].id);
  assert.equal(migrated.layers[0].visible, true);
  for (const key of ['kind', 'text', 'color', 'background', 'font', 'opacity', 'scale', 'x', 'y', 'rotation'] as const) assert.equal(migrated.layers[0][key], legacy[key]);
  assert.equal(migrated.blend, legacy.blend);
  assert.equal(migrated.confidence, legacy.confidence);
  assert.deepEqual(validateEditor(initialEditor()), initialEditor());
});

test('v1 image project migrates with actual asset.png and supports image removal', () => {
  const files = unzipSync(projectBytes);
  files['editor.json'] = strToU8(JSON.stringify(legacyEditor('image')));
  files['asset.png'] = png;
  const migrated = readProject(zipSync(files));
  assert.equal(migrated.editor.version, 2);
  assert.equal(migrated.editor.layers[0].asset, 'asset.png');
  assert.deepEqual(migrated.assets['asset.png'], png);
  const reopened = readProject(saveProject(migrated, migrated.editor));
  assert.deepEqual(reopened.editor, migrated.editor);
  assert.deepEqual(reopened.assets['asset.png'], png);
  const saved = saveProject(reopened, initialEditor());
  assert.equal(unzipSync(saved)['asset.png'], undefined);
  assert.deepEqual(readProject(saved).assets, {});
});

test('duplicate identifiers and missing image assets fail during validation and persistence', () => {
  const duplicate = layeredEditor();
  duplicate.layers[1].id = duplicate.layers[0].id;
  duplicate.selectedLayer = duplicate.layers[0].id;
  assert.throws(() => validateEditor(duplicate), /unique/i);
  const project = readProject(projectBytes);
  assert.throws(() => saveProject(project, layeredEditor(), {}), /missing.*image asset/i);
  const files = unzipSync(projectBytes);
  files['editor.json'] = strToU8(JSON.stringify(layeredEditor()));
  assert.throws(() => readProject(zipSync(files)), /missing.*image asset/i);
  const hidden = layeredEditor();
  hidden.layers[1].visible = false;
  assert.throws(() => saveProject(project, hidden, {}), /missing.*image asset/i);
});
