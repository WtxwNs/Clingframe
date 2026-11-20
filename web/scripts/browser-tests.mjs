import { spawnSync } from 'node:child_process';
import { mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { resolve } from 'node:path';

const web = fileURLToPath(new URL('..', import.meta.url));
const cache = resolve(web, '../.cache');
const temporary = resolve(cache, 'browser-temporary');
mkdirSync(temporary, { recursive: true });
const result = spawnSync(process.execPath, [resolve(web, 'node_modules/@playwright/test/cli.js'), ...process.argv.slice(2)], {
  cwd: web,
  stdio: 'inherit',
  windowsHide: true,
  env: { ...process.env, PLAYWRIGHT_BROWSERS_PATH: resolve(cache, 'playwright-browsers'), TEMP: temporary, TMP: temporary, TMPDIR: temporary },
});
if (result.error) throw result.error;
process.exitCode = result.status ?? 1;
