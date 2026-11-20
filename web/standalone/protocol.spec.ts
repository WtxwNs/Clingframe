import { test, expect } from '@playwright/test';
import { mkdirSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

test('file protocol provides the actual media and graphics capabilities', async ({ page }) => {
  await page.goto(pathToFileURL(resolve('standalone/protocol.html')).href);
  const capabilities = await page.evaluate(async () => {
    const canvas = document.createElement('canvas');
    const gl = canvas.getContext('webgl2');
    const avc = typeof VideoEncoder === 'function' ? await VideoEncoder.isConfigSupported({ codec: 'avc1.42002a', width: 1224, height: 1024, bitrate: 12_000_000, framerate: 12 }) : undefined;
    return { protocol: location.protocol, secure: isSecureContext, webgl2: !!gl, videoDecoder: typeof VideoDecoder, videoEncoder: typeof VideoEncoder, avc: avc?.supported === true, download: 'download' in document.createElement('a') };
  });
  expect(capabilities).toEqual({ protocol: 'file:', secure: true, webgl2: true, videoDecoder: 'function', videoEncoder: 'function', avc: true, download: true });
  const directory = resolve('../.cache/standalone-downloads'); mkdirSync(directory, { recursive: true });
  writeFileSync(resolve(directory, 'capabilities.json'), JSON.stringify(capabilities, null, 2));
  console.log(JSON.stringify(capabilities));
});
