import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './standalone', timeout: 180000,
  expect: { timeout: 20000 }, workers: 1, retries: 0,
  reporter: 'list', outputDir: '../.cache/standalone-results',
  use: {
    browserName: 'chromium', headless: true,
    viewport: { width: 1440, height: 1000 }, acceptDownloads: true,
    screenshot: 'off', video: 'off', trace: 'off',
  },
});
