import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './e2e',
  timeout: 180000,
  expect: { timeout: 20000 },
  retries: 0,
  workers: 1,
  reporter: 'list',
  outputDir: '../.cache/browser-results',
  use: {
    browserName: 'chromium', headless: true, viewport: { width: 1600, height: 1100 },
    baseURL: 'http://127.0.0.1:5174', acceptDownloads: true,
    screenshot: 'off', video: 'off', trace: 'off',
  },
  webServer: {
    command: 'node node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5174 --strictPort',
    url: 'http://127.0.0.1:5174', reuseExistingServer: false, timeout: 30000,
  },
});
