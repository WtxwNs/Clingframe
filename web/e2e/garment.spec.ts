import { test, expect } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { readProject } from '../src/project';

test('HTTP editor opens the attributed garment example with its saved panel label', async ({ page }) => {
  const template = readProject(new Uint8Array(readFileSync('public/examples/garment.clingframe')));
  const credit = new TextDecoder('utf-8', { fatal: true }).decode(template.files['SOURCE.txt']);
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.goto('/');
  await page.getByRole('button', { name: 'Try garment marker', exact: true }).click();
  await expect(page.locator('#loading-state')).toBeHidden({ timeout: 90000 });
  await expect(page.locator('#project-status')).toHaveText('SURFACE READY');
  await expect(page.getByRole('textbox', { name: 'Design text', exact: true })).toHaveValue('FOLD\n01');
  await page.getByRole('button', { name: 'Source credit', exact: true }).click();
  expect(await page.locator('.source-credit-dialog pre').textContent()).toBe(credit);
  await page.getByRole('button', { name: 'Close source credit', exact: true }).click();
  expect(errors).toEqual([]);
});
