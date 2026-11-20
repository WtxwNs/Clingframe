import { test, expect } from '@playwright/test';
import { mkdirSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';

test('editor controls remain reachable on desktop and narrow viewports', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: 'Try cloth surface', exact: true }).click();
  await expect(page.locator('#loading-state')).toBeHidden({ timeout: 90000 });
  await expect(page.locator('#project-status')).toHaveText('SURFACE READY');
  const controls = ['create-surface', 'open-project', 'save-project', 'export-video', 'text-tab', 'image-tab', 'design-text', 'font', 'opacity', 'position-x', 'position-y', 'rotation', 'confidence', 'play', 'sound', 'loop', 'seek'];
  const results = [];
  for (const [width, height] of [[1920, 1080], [1440, 900], [1366, 768], [1024, 768], [768, 1024], [390, 844]]) {
    await page.setViewportSize({ width, height });
    const documentWidth = await page.locator('body').evaluate(body => ({ body: body.scrollWidth, document: document.documentElement.scrollWidth }));
    const inaccessible: string[] = [];
    for (const id of controls) {
      const control = page.locator(`#${id}`);
      if (!await control.isVisible()) { inaccessible.push(`${id}: hidden`); continue; }
      await control.scrollIntoViewIfNeeded();
      const box = await control.boundingBox();
      if (!box || box.x < -.5 || box.x + box.width > width + .5 || box.y < -.5 || box.y + box.height > height + .5) inaccessible.push(`${id}: outside viewport`);
      const typography = await control.evaluate(node => ({ text: node.textContent?.trim(), size: parseFloat(getComputedStyle(node).fontSize), svg: !!node.querySelector('svg') }));
      if (typography.text && typography.size === 0 && !typography.svg) inaccessible.push(`${id}: text has zero font size`);
      await control.click({ trial: true });
    }
    const result = { width, height, documentWidth, inaccessible };
    results.push(result);
    console.log(JSON.stringify(result));
    expect.soft(documentWidth.document, `${width}px viewport horizontal overflow`).toBeLessThanOrEqual(width);
    expect.soft(inaccessible, `${width}px viewport controls`).toEqual([]);
  }
  const directory = resolve('../.cache/browser-downloads');
  mkdirSync(directory, { recursive: true });
  writeFileSync(resolve(directory, 'layout-check.json'), JSON.stringify(results, null, 2));
});

test('narrow start screen and surface creator preserve reachable actions', async ({ page }) => {
  for (const width of [768, 390, 320]) {
    await page.setViewportSize({ width, height: 844 });
    await page.goto('/');
    for (const selector of ['#try-garment', '#try-surface', '#try-paper-surface', '#empty-create', '#empty-open']) {
      const control = page.locator(selector);
      await control.click({ trial: true });
      const box = await control.boundingBox();
      expect(box!.x).toBeGreaterThanOrEqual(0);
      expect(box!.x + box!.width).toBeLessThanOrEqual(width);
    }
    await page.locator('#empty-create').click();
    await expect(page.locator('.author-dialog')).toBeVisible();
    for (const id of ['choose-empty', 'choose', 'close']) {
      const control = page.locator(`.author-dialog [data-id="${id}"]`);
      await control.scrollIntoViewIfNeeded();
      if (await control.isEnabled()) await control.click({ trial: true });
      const box = await control.boundingBox();
      expect(box!.x).toBeGreaterThanOrEqual(0);
      expect(box!.x + box!.width).toBeLessThanOrEqual(width);
    }
    await page.getByRole('button', { name: 'Close surface creator', exact: true }).click();
    expect(await page.locator('body').evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
  }
});
