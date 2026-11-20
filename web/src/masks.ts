import { deflateSync, inflateSync } from 'fflate';
import type { Manifest } from './project';

export class MaskFrames {
  private current = -1;
  private pixels?: Uint8Array;

  constructor(readonly width: number, readonly height: number, private readonly frames: Uint8Array[]) {}

  at(frame: number) {
    if (!Number.isInteger(frame) || frame < 0 || frame >= this.frames.length) throw new Error('The foreground mask frame is outside the project.');
    if (this.current !== frame) {
      this.pixels = inflateSync(this.frames[frame]);
      if (this.pixels.length !== this.width * this.height) throw new Error('A foreground mask frame has an invalid pixel count.');
      this.current = frame;
    }
    return this.pixels!;
  }
}

function seekMaskFrame(media: HTMLVideoElement, time: number) {
  return new Promise<void>((resolve, reject) => {
    const cleanup = () => { clearTimeout(timer); media.removeEventListener('seeked', done); media.removeEventListener('error', failed); };
    const done = () => { cleanup(); resolve(); };
    const failed = () => { cleanup(); reject(new Error('The foreground mask video could not decode a frame. Recompile the project with a playable mask video.')); };
    const timer = setTimeout(() => { cleanup(); reject(new Error('A foreground mask frame could not decode within 15 seconds.')); }, 15000);
    media.addEventListener('seeked', done, { once: true });
    media.addEventListener('error', failed, { once: true });
    media.currentTime = time;
  });
}

export async function decodeMasks(media: HTMLVideoElement, manifest: Manifest, onProgress: (completed: number) => void) {
  if (manifest.width * manifest.height > 16_777_216) throw new Error('Foreground mask decoding supports up to 16 megapixels per frame. Reduce the video resolution before compiling this project.');
  const canvas = document.createElement('canvas');
  canvas.width = manifest.width; canvas.height = manifest.height;
  const context = canvas.getContext('2d', { willReadFrequently: true });
  if (!context) throw new Error('The browser could not allocate a foreground mask decoder.');
  const frames: Uint8Array[] = [];
  let compressedBytes = 0;
  for (let frame = 0; frame < manifest.frame_count; frame++) {
    await seekMaskFrame(media, Math.min((frame + .5) / manifest.fps, media.duration - .000001));
    context.drawImage(media, 0, 0);
    const rgba = context.getImageData(0, 0, manifest.width, manifest.height).data;
    const alpha = new Uint8Array(manifest.width * manifest.height);
    for (let pixel = 0; pixel < alpha.length; pixel++) alpha[pixel] = rgba[pixel * 4];
    const compressed = deflateSync(alpha, { level: 1 });
    compressedBytes += compressed.length;
    if (compressedBytes > 256 * 1024 * 1024) throw new Error('Decoded foreground masks exceed the 256 MB browser cache limit. Compile a shorter clip or reduce its resolution.');
    frames.push(compressed);
    onProgress(frame + 1);
  }
  return new MaskFrames(manifest.width, manifest.height, frames);
}
