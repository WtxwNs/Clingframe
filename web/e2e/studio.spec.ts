import { test, expect, type Page } from '@playwright/test';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { basename, resolve } from 'node:path';
import { readProject } from '../src/project';

const downloads = resolve('../.cache/browser-downloads');
const original = readProject(new Uint8Array(readFileSync('public/examples/cloth.clingframe')));

async function save(page: Page, name: string) {
  const pending = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Save project', exact: true }).click();
  const download = await pending;
  const path = resolve(downloads, name);
  await download.saveAs(path);
  expect(await download.failure()).toBeNull();
  return { path, project: readProject(new Uint8Array(readFileSync(path))) };
}

async function open(page: Page, path: string) {
  const pending = page.waitForEvent('filechooser');
  await page.getByRole('button', { name: 'Open project', exact: true }).click();
  await (await pending).setFiles(path);
  await expect(page.locator('#loading-state')).toBeHidden({ timeout: 90000 });
  await expect(page.locator('#project-status')).toHaveText('SURFACE READY');
}

test('real surface editing, motion correction, ZIP reopening and encoded video export', async ({ page }) => {
  mkdirSync(downloads, { recursive: true });
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.goto('/');
  await expect(page.getByRole('button', { name: 'Try cloth surface', exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Try cloth surface', exact: true }).click();
  await expect(page.locator('#loading-state')).toBeHidden({ timeout: 90000 });
  await expect(page.locator('#project-status')).toHaveText('SURFACE READY');
  await expect(page.locator('#preview')).toBeVisible();
  console.log('Opened real tracked surface with foreground masks.');

  await page.getByRole('textbox', { name: 'Design text', exact: true }).fill('PINNED TO\nTHE SCENE');
  await page.locator('#font').selectOption('serif');
  await page.locator('#position-y').fill('68');
  const chooser = page.waitForEvent('filechooser');
  await page.locator('#image-tab').click();
  await (await chooser).setFiles(resolve('public/examples/design.png'));
  await expect(page.locator('.design-layer')).toHaveCount(2);
  await expect(page.locator('#loading-state')).toBeHidden();
  await page.locator('#position-x').fill('55');
  await page.locator('#position-y').fill('35');
  await page.locator('#scale').focus();
  for (let i = 0; i < 20; i++) await page.keyboard.press('ArrowLeft');
  await page.locator('#opacity').focus();
  for (let i = 0; i < 15; i++) await page.keyboard.press('ArrowLeft');
  await page.getByRole('button', { name: 'Hide layer: design.png', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Show layer: design.png', exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Show layer: design.png', exact: true }).click();
  await page.getByRole('button', { name: 'Move layer backward: design.png', exact: true }).click();
  const layered = await save(page, 'layered.clingframe');
  expect(layered.project.editor.layers.map(layer => layer.kind)).toEqual(['image', 'text']);
  expect(layered.project.editor.layers[0]).toMatchObject({ visible: true, opacity: .85, scale: .6, x: .55, y: .35 });
  expect(layered.project.editor.layers[1]).toMatchObject({ text: 'PINNED TO\nTHE SCENE', font: 'serif', y: .68 });
  expect(layered.project.assets[layered.project.editor.layers[0].asset!].byteLength).toBeGreaterThan(1000);
  await open(page, layered.path);
  await expect(page.locator('.design-layer')).toHaveCount(2);
  await page.locator('.design-layer-select').filter({ hasText: 'PINNED TO THE SCENE' }).click();
  await expect(page.getByRole('textbox', { name: 'Design text', exact: true })).toHaveValue('PINNED TO\nTHE SCENE');
  console.log('Saved and reopened simultaneous image and text layers.');

  await page.getByRole('button', { name: 'Correct motion', exact: true }).click();
  await page.locator('#seek').focus(); await page.keyboard.press('End');
  await expect(page.locator('.motion-panel [data-id="frame"]')).toHaveText('FRAME 064');
  await page.getByRole('button', { name: 'Previous video frame', exact: true }).click();
  await expect(page.locator('.motion-panel [data-id="frame"]')).toHaveText('FRAME 063');
  const frame = 62, vertex = 24;
  const overlay = await page.locator('.motion-overlay').boundingBox();
  expect(overlay).not.toBeNull();
  const { width, height } = original.manifest;
  const scale = Math.min(overlay!.width / width, overlay!.height / height);
  const [px, py] = original.surface.vertices[frame][vertex];
  const x = overlay!.x + (overlay!.width - width * scale) / 2 + px * scale;
  const y = overlay!.y + (overlay!.height - height * scale) / 2 + py * scale;
  await page.mouse.move(x, y); await page.mouse.down();
  await expect(page.locator('.motion-panel [data-id="point"]')).toHaveText('POINT 25');
  await page.mouse.move(x + 3 * scale, y - 2 * scale, { steps: 8 }); await page.mouse.up();
  await expect(page.locator('.motion-panel [data-id="count"]')).toHaveText('1');
  await expect(page.locator('.motion-error')).toBeHidden();
  const corrected = await save(page, 'corrected.clingframe');
  expect(corrected.project.motion?.keyframes).toHaveLength(1);
  expect(corrected.project.motion!.keyframes[0]).toMatchObject({ frame, vertex });
  expect(corrected.project.motion!.keyframes[0].dx).toBeCloseTo(3, 1);
  expect(corrected.project.motion!.keyframes[0].dy).toBeCloseTo(-2, 1);
  await page.getByRole('button', { name: 'Undo', exact: true }).click();
  await expect(page.locator('.motion-panel [data-id="count"]')).toHaveText('0');
  const restored = await save(page, 'restored.clingframe');
  expect(restored.project.surface).toEqual(original.surface);
  expect(restored.project.motion).toBeUndefined();
  await page.getByRole('button', { name: 'Redo', exact: true }).click();
  await expect(page.locator('.motion-panel [data-id="count"]')).toHaveText('1');
  await open(page, corrected.path);
  console.log('Dragged a real mesh point, verified saved correction, undid and restored it.');

  const cancelledDownloads: string[] = [];
  const collectCancelledDownload = (download: { suggestedFilename(): string }) => cancelledDownloads.push(download.suggestedFilename());
  page.on('download', collectCancelledDownload);
  await page.getByRole('button', { name: 'Export video', exact: true }).click();
  await expect(page.locator('#export-progress')).toBeVisible();
  await page.getByRole('button', { name: 'Cancel export', exact: true }).click();
  await expect(page.locator('#export-progress')).toBeHidden();
  await expect(page.locator('#notice-text')).toHaveText('Export cancelled. Your design remains in the editor.');
  await expect(page.getByRole('button', { name: 'Export video', exact: true })).toBeEnabled();
  expect(cancelledDownloads).toEqual([]);
  page.off('download', collectCancelledDownload);

  const pendingVideo = page.waitForEvent('download', { timeout: 60000 });
  await page.getByRole('button', { name: 'Export video', exact: true }).click();
  const exported = await pendingVideo;
  const videoPath = resolve(downloads, exported.suggestedFilename());
  await exported.saveAs(videoPath);
  expect(await exported.failure()).toBeNull();
  expect(readFileSync(videoPath).byteLength).toBeGreaterThan(10000);
  await expect(page.locator('#export-progress')).toBeHidden();
  expect(errors).toEqual([]);
  writeFileSync(resolve(downloads, 'browser-run.json'), JSON.stringify({ browser: 'Chromium', video: videoPath, correctedProject: corrected.path, layeredProject: layered.path, restoredProject: restored.path, pageErrors: errors, screenshots: false, screenRecording: false }, null, 2));
  console.log(`Actual encoded video downloaded: ${videoPath}`);
});

test('exports an explicitly labelled audio calibration project through the actual encoder', async ({ page }) => {
  test.skip(!process.env.CLINGFRAME_AUDIO_PROJECT, 'Set CLINGFRAME_AUDIO_PROJECT to a declared audio calibration template.');
  mkdirSync(downloads, { recursive: true });
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.goto('/');
  await open(page, process.env.CLINGFRAME_AUDIO_PROJECT!);
  await page.getByRole('textbox', { name: 'Design text', exact: true }).fill('AUDIO\nIN MOTION');
  const pending = page.waitForEvent('download', { timeout: 60000 });
  await page.getByRole('button', { name: 'Export video', exact: true }).click();
  const download = await pending;
  const path = resolve(downloads, `${basename(process.env.CLINGFRAME_AUDIO_PROJECT!, '.clingframe')}.${download.suggestedFilename().split('.').pop()}`);
  await download.saveAs(path);
  expect(await download.failure()).toBeNull();
  expect(readFileSync(path).byteLength).toBeGreaterThan(10000);
  expect(errors).toEqual([]);
  console.log(`Actual audio calibration export downloaded: ${path}`);
});
