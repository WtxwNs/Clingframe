import { defineConfig } from '@playwright/test';
import base from './playwright.config';

export default defineConfig({
  ...base,
  testDir: './demo',
  testMatch: '**/*.demo.ts',
  timeout: 120000,
  outputDir: '../.cache/demo/browser',
  use: {
    ...base.use,
    viewport: { width: 1440, height: 1000 },
    video: { mode: 'on', size: { width: 1440, height: 1000 } },
    screenshot: 'off', trace: 'off',
  },
});
