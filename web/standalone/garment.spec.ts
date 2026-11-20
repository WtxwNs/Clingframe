import { test, expect } from '@playwright/test';
import { copyFileSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { ALL_FORMATS, BufferSource, Input } from 'mediabunny';
import { readProject } from '../src/project';

test('garment panel label retains source credit through reopening and actual video export', async ({ page }) => {
  const directory = resolve('../.cache/standalone-garment');
  mkdirSync(directory, { recursive: true });
  const html = resolve(directory, 'Clingframe.html');
  copyFileSync(resolve('../.cache/standalone/Clingframe.html'), html);
  const template = readProject(new Uint8Array(readFileSync('public/examples/garment.clingframe')));
  const creditBytes = template.files['SOURCE.txt'];
  expect(creditBytes.byteLength).toBeGreaterThan(0);
  const credit = new TextDecoder('utf-8', { fatal: true }).decode(creditBytes);
  const errors: string[] = [], network: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('request', request => { if (/^https?:/i.test(request.url())) network.push(request.url()); });
  await page.goto(pathToFileURL(html).href);
  await expect(page.getByRole('button', { name: 'Source credit', exact: true })).toBeHidden();
  await page.getByRole('button', { name: 'Try garment marker', exact: true }).click();
  await expect(page.locator('#loading-state')).toBeHidden({ timeout: 90000 });
  await expect(page.locator('#project-status')).toHaveText('SURFACE READY');
  await expect(page.getByRole('textbox', { name: 'Design text', exact: true })).toHaveValue('FOLD\n01');
  for (const width of [1440, 390]) {
    await page.setViewportSize({ width, height: 1000 });
    const button = page.getByRole('button', { name: 'Source credit', exact: true });
    await button.click({ trial: true });
    const box = await button.boundingBox();
    expect(box!.x).toBeGreaterThanOrEqual(0);
    expect(box!.x + box!.width).toBeLessThanOrEqual(width);
    expect(await page.locator('body').evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
  }
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.getByRole('button', { name: 'Source credit', exact: true }).click();
  expect(await page.locator('.source-credit-dialog pre').textContent()).toBe(credit);
  await expect(page.locator('.source-credit-dialog pre > *')).toHaveCount(0);
  const creditDownload = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Save source credit', exact: true }).click();
  const sourcePath = resolve(directory, 'SOURCE.txt');
  await (await creditDownload).saveAs(sourcePath);
  expect(new Uint8Array(readFileSync(sourcePath))).toEqual(creditBytes);
  await page.getByRole('button', { name: 'Close source credit', exact: true }).click();
  const saving = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Save project', exact: true }).click();
  const projectPath = resolve(directory, 'garment-marker.clingframe');
  await (await saving).saveAs(projectPath);
  const saved = readProject(new Uint8Array(readFileSync(projectPath)));
  expect(saved.editor).toEqual(template.editor);
  expect(saved.surface).toEqual(template.surface);
  expect(saved.files['SOURCE.txt']).toEqual(creditBytes);
  expect(saved.files['provenance.json']).toEqual(template.files['provenance.json']);
  for (const file of [template.manifest.source, template.manifest.surface, template.manifest.occlusion].filter(Boolean)) {
    expect(saved.files[file!]).toEqual(template.files[file!]);
  }
  const opening = page.waitForEvent('filechooser');
  await page.getByRole('button', { name: 'Open project', exact: true }).click();
  await (await opening).setFiles(projectPath);
  await expect(page.locator('#loading-state')).toBeHidden({ timeout: 90000 });
  await expect(page.getByRole('textbox', { name: 'Design text', exact: true })).toHaveValue('FOLD\n01');
  await page.getByRole('button', { name: 'Source credit', exact: true }).click();
  expect(await page.locator('.source-credit-dialog pre').textContent()).toBe(credit);
  await page.getByRole('button', { name: 'Close source credit', exact: true }).click();
  const encoding = page.waitForEvent('download', { timeout: 90000 });
  await page.getByRole('button', { name: 'Export video', exact: true }).click();
  const video = await encoding;
  const videoPath = resolve(directory, 'garment-marker.mp4');
  expect(video.suggestedFilename()).toMatch(/\.mp4$/);
  await video.saveAs(videoPath);
  expect(await video.failure()).toBeNull();
  const input = new Input({ formats: ALL_FORMATS, source: new BufferSource(new Uint8Array(readFileSync(videoPath))) });
  try {
    expect((await input.getMetadataTags()).comment).toBe(credit);
  } finally { input.dispose(); }
  const replacing = page.waitForEvent('filechooser');
  await page.getByRole('button', { name: 'Open project', exact: true }).click();
  await (await replacing).setFiles(resolve('public/examples/cloth.clingframe'));
  await expect(page.locator('#loading-state')).toBeHidden({ timeout: 90000 });
  await expect(page.getByRole('button', { name: 'Source credit', exact: true })).toBeHidden();
  expect(errors).toEqual([]); expect(network).toEqual([]);
  const report = { html, projectPath, videoPath, sourcePath, sourceCreditPreserved: true,
    videoCommentMatches: true, sourceAndTrackingUnchanged: true, reopened: true, pageErrors: errors, networkRequests: network };
  writeFileSync(resolve(directory, 'browser-check.json'), JSON.stringify(report, null, 2));
  console.log(JSON.stringify(report));
});
