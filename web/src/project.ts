import { strFromU8, strToU8, unzipSync, zipSync } from 'fflate';
import { applyMotion, type MotionKeyframe } from './motion-math';

export interface Manifest {
  version: 1;
  width: number;
  height: number;
  fps: number;
  frame_count: number;
  reference_frame: number;
  source: string;
  surface: string;
  name?: string;
  surface_aspect_ratio?: number;
  occlusion?: string;
  [key: string]: unknown;
}

export interface Surface {
  vertices: number[][][];
  uv: number[][];
  triangles: number[][];
  confidence: number[][];
}

export interface DesignLayer {
  id: string;
  name: string;
  kind: 'text' | 'image';
  visible: boolean;
  text: string;
  color: string;
  background: string;
  font: 'sans' | 'serif' | 'mono';
  opacity: number;
  scale: number;
  x: number;
  y: number;
  rotation: number;
  asset?: string;
}

export interface EditorState {
  version: 2;
  layers: DesignLayer[];
  selectedLayer: string | null;
  blend: 'normal' | 'multiply' | 'screen';
  confidence: number;
}

export interface Project {
  manifest: Manifest;
  surface: Surface;
  files: Record<string, Uint8Array>;
  editor: EditorState;
  assets: Record<string, Uint8Array>;
  originalSurface?: Surface;
  motion?: { version: 1; base_surface: 'surface.original.json'; keyframes: MotionKeyframe[] };
}

export const initialLayer = (id = 'text-1', kind: DesignLayer['kind'] = 'text'): DesignLayer => ({
  id, name: kind === 'text' ? 'Text' : 'Artwork', kind, visible: true, text: 'MAKE\nYOUR MARK.', color: '#f5eee0',
  background: 'transparent', font: 'sans', opacity: 1, scale: .8,
  x: .5, y: .5, rotation: 0,
  ...(kind === 'image' ? { asset: `assets/${id}.png` } : {}),
});

export const initialEditor = (): EditorState => ({
  version: 2, layers: [initialLayer()], selectedLayer: 'text-1', blend: 'normal', confidence: .3,
});

function requireValue(condition: unknown, message: string): asserts condition {
  if (!condition) throw new Error(message);
}

const finite = (value: unknown): value is number => typeof value === 'number' && Number.isFinite(value);
const positiveInteger = (value: unknown) => finite(value) && Number.isInteger(value) && value > 0;

export function validateSurface(manifest: Manifest, surface: Surface) {
  requireValue(manifest && typeof manifest === 'object', 'The project manifest must be a JSON object.');
  requireValue(manifest.version === 1, 'This project needs manifest version 1.');
  requireValue(positiveInteger(manifest.width) && positiveInteger(manifest.height), 'Video width and height must be positive integers.');
  requireValue(finite(manifest.fps) && manifest.fps > 0 && manifest.fps <= 240, 'The project frame rate must be between 0 and 240 fps.');
  requireValue(positiveInteger(manifest.frame_count), 'The project needs a positive frame count.');
  requireValue(Number.isInteger(manifest.reference_frame) && manifest.reference_frame >= 0 && manifest.reference_frame < manifest.frame_count, 'The reference frame is outside the video.');
  if (manifest.name !== undefined) requireValue(typeof manifest.name === 'string' && manifest.name.length <= 200, 'The project name must be text with at most 200 characters.');
  if (manifest.surface_aspect_ratio !== undefined) requireValue(finite(manifest.surface_aspect_ratio) && manifest.surface_aspect_ratio > 0, 'The surface aspect ratio must be positive.');
  requireValue(surface && Array.isArray(surface.uv) && surface.uv.length >= 3, 'The surface needs at least three texture coordinates.');
  const count = surface.uv.length;
  requireValue(surface.uv.every(uv => Array.isArray(uv) && uv.length === 2 && uv.every(n => finite(n) && n >= 0 && n <= 1)), 'Surface UV coordinates must be finite values between 0 and 1.');
  requireValue(Array.isArray(surface.vertices) && surface.vertices.length === manifest.frame_count, 'The tracked frame count does not match the manifest.');
  requireValue(surface.vertices.every(frame => Array.isArray(frame) && frame.length === count && frame.every(point => Array.isArray(point) && point.length === 2 && point.every(finite))), 'Every frame must contain one finite X/Y position per surface vertex.');
  requireValue(Array.isArray(surface.confidence) && surface.confidence.length === manifest.frame_count && surface.confidence.every(frame => Array.isArray(frame) && frame.length === count && frame.every(n => finite(n) && n >= 0 && n <= 1)), 'Every tracked vertex needs a confidence value between 0 and 1.');
  requireValue(Array.isArray(surface.triangles) && surface.triangles.length > 0, 'The surface contains no triangles.');
  requireValue(surface.triangles.every(triangle => Array.isArray(triangle) && triangle.length === 3 && new Set(triangle).size === 3 && triangle.every(n => Number.isInteger(n) && n >= 0 && n < count)), 'A surface triangle contains an invalid vertex index.');
}

function validateLayer(value: DesignLayer) {
  requireValue(value && typeof value === 'object', 'Every design layer must be a JSON object.');
  requireValue(typeof value.id === 'string' && /^[a-z0-9_-]{1,80}$/i.test(value.id), 'A design layer has an invalid identifier.');
  requireValue(typeof value.name === 'string' && value.name.length <= 200, 'A design layer has an invalid name.');
  requireValue(['text', 'image'].includes(value.kind) && typeof value.visible === 'boolean', 'A design layer has an unsupported type or visibility.');
  requireValue(typeof value.text === 'string' && value.text.length <= 10000, 'The saved text is invalid or too long.');
  requireValue(/^#[0-9a-f]{6}$/i.test(value.color), 'The design color must be a six-digit hex color.');
  requireValue(value.background === 'transparent' || /^#[0-9a-f]{6}$/i.test(value.background), 'The design background is invalid.');
  requireValue(['sans', 'serif', 'mono'].includes(value.font), 'The saved font is unsupported.');
  requireValue(finite(value.opacity) && value.opacity >= 0 && value.opacity <= 1, 'Layer opacity must be between 0 and 1.');
  requireValue(finite(value.scale) && value.scale > 0 && value.scale <= 4 && finite(value.x) && finite(value.y) && Math.abs(value.x) <= 4 && Math.abs(value.y) <= 4 && finite(value.rotation), 'The saved design transform is invalid.');
  if (value.kind === 'image') requireValue(typeof value.asset === 'string' && (value.asset === 'asset.png' || /^assets\/[a-z0-9_-]+\.png$/i.test(value.asset)), 'An image layer has an invalid asset path.');
}

export function validateEditor(input: unknown): EditorState {
  const value = input as EditorState;
  requireValue(value && typeof value === 'object', 'The saved design must be a JSON object.');
  if ((value as unknown as { version: number }).version === 1) {
    const old = input as DesignLayer & { blend: EditorState['blend']; confidence: number };
    const { kind, text, color, background, font, opacity, scale, x, y, rotation } = old;
    return validateEditor({ version: 2, layers: [{ id: 'layer-1', name: kind === 'image' ? 'Artwork' : 'Text', kind, visible: true, text, color, background, font, opacity, scale, x, y, rotation, ...(kind === 'image' ? { asset: 'asset.png' } : {}) }], selectedLayer: 'layer-1', blend: old.blend, confidence: old.confidence });
  }
  requireValue(value.version === 2 && Array.isArray(value.layers) && value.layers.length <= 32, 'The saved design must use editor version 2 with at most 32 layers.');
  value.layers.forEach(validateLayer);
  requireValue(new Set(value.layers.map(layer => layer.id)).size === value.layers.length, 'Design layer identifiers must be unique.');
  requireValue(value.selectedLayer === null ? value.layers.length === 0 : value.layers.some(layer => layer.id === value.selectedLayer), 'The selected design layer is missing.');
  requireValue(['normal', 'multiply', 'screen'].includes(value.blend), 'The saved blend mode is unsupported.');
  requireValue(finite(value.confidence) && value.confidence >= 0 && value.confidence <= 1, 'Confidence must be between 0 and 1.');
  return value;
}

function fileAt(files: Record<string, Uint8Array>, name: unknown, description: string): Uint8Array {
  requireValue(typeof name === 'string' && !!files[name]?.length, `The project is missing ${description}.`);
  return files[name];
}

export function readProject(bytes: Uint8Array): Project {
  requireValue(bytes.byteLength <= 512 * 1024 * 1024, 'This browser editor accepts projects up to 512 MB.');
  let totalSize = 0;
  const files = unzipSync(bytes, { filter: entry => {
    totalSize += entry.originalSize;
    requireValue(totalSize <= 768 * 1024 * 1024, 'The unpacked project exceeds the 768 MB browser limit.');
    return true;
  } });
  const manifest: Manifest = JSON.parse(strFromU8(fileAt(files, 'manifest.json', 'manifest.json')));
  requireValue(manifest && typeof manifest === 'object', 'The project manifest must be a JSON object.');
  fileAt(files, manifest.source, 'the source video');
  const surface: Surface = JSON.parse(strFromU8(fileAt(files, manifest.surface, 'surface.json')));
  validateSurface(manifest, surface);
  if (manifest.occlusion) fileAt(files, manifest.occlusion, 'the foreground occlusion video');
  const editor = files['editor.json'] ? validateEditor(JSON.parse(strFromU8(files['editor.json']))) : initialEditor();
  const assets: Record<string, Uint8Array> = {};
  for (const layer of editor.layers) if (layer.kind === 'image') assets[layer.asset!] = fileAt(files, layer.asset, `image asset ${layer.asset}`);
  let originalSurface: Surface | undefined;
  let motion: Project['motion'];
  if (files['motion.json']) {
    motion = JSON.parse(strFromU8(files['motion.json']));
    requireValue(motion && motion.version === 1 && motion.base_surface === 'surface.original.json' && Array.isArray(motion.keyframes), 'The saved motion corrections have an unsupported format.');
    requireValue(manifest.surface !== motion.base_surface, 'The corrected surface and original tracking must use different files.');
    originalSurface = JSON.parse(strFromU8(fileAt(files, motion.base_surface, 'surface.original.json')));
    validateSurface(manifest, originalSurface!);
    const expected = applyMotion(originalSurface!, manifest.reference_frame, motion.keyframes);
    const same = expected.vertices.length === surface.vertices.length
      && expected.vertices.every((frame, t) => frame.length === surface.vertices[t].length && frame.every((point, p) => point.every((value, xy) => Math.abs(value - surface.vertices[t][p][xy]) <= 1e-5)))
      && JSON.stringify(expected.uv) === JSON.stringify(surface.uv)
      && JSON.stringify(expected.triangles) === JSON.stringify(surface.triangles)
      && JSON.stringify(expected.confidence) === JSON.stringify(surface.confidence);
    requireValue(same, 'Saved motion corrections do not match the project surface. Reopen the original tracked project or export a consistent corrected project.');
  }
  return { manifest, surface, files, editor, assets, originalSurface, motion };
}

export function withMotion(project: Project, keyframes: MotionKeyframe[]): Project {
  requireValue(project.manifest.surface !== 'surface.original.json', 'Rename the project surface file before adding corrections; surface.original.json is reserved for the original tracking.');
  const originalSurface = project.originalSurface || project.surface;
  const surface = applyMotion(originalSurface, project.manifest.reference_frame, keyframes);
  return { ...project, surface, originalSurface, motion: { version: 1, base_surface: 'surface.original.json', keyframes: keyframes.map(key => ({ ...key })) } };
}

export function saveProject(project: Project, editor: EditorState, assets = project.assets): Uint8Array {
  validateEditor(editor);
  const files: Record<string, Uint8Array> = { ...project.files, 'editor.json': strToU8(JSON.stringify(editor, null, 2)) };
  const usedAssets = new Set(editor.layers.filter(layer => layer.kind === 'image').map(layer => layer.asset!));
  for (const layer of project.editor.layers) if (layer.asset && !usedAssets.has(layer.asset)) delete files[layer.asset];
  for (const path of usedAssets) files[path] = fileAt(assets, path, `image asset ${path}`);
  if (project.motion && project.originalSurface) {
    const originalBytes = project.files[project.motion.base_surface] || project.files[project.manifest.surface];
    if (project.motion.keyframes.length) {
      files[project.motion.base_surface] = originalBytes;
      files[project.manifest.surface] = strToU8(JSON.stringify(project.surface));
      files['motion.json'] = strToU8(JSON.stringify(project.motion));
    } else {
      files[project.manifest.surface] = originalBytes;
      delete files['motion.json']; delete files[project.motion.base_surface];
    }
  }
  return zipSync(Object.fromEntries(Object.entries(files).map(([path, bytes]) => [path, [bytes, { level: /\.(mp4|webm|png|jpg|jpeg)$/i.test(path) ? 0 : 6 }]])) as Parameters<typeof zipSync>[0]);
}

export function frameAt(time: number, manifest: Manifest) {
  return Math.max(0, Math.min(manifest.frame_count - 1, Math.floor(time * manifest.fps + 1e-6)));
}

export function surfaceAspect(project: Project) {
  if (project.manifest.surface_aspect_ratio) return project.manifest.surface_aspect_ratio;
  const vertices = project.surface.vertices[project.manifest.reference_frame];
  const xs = vertices.map(p => p[0]); const ys = vertices.map(p => p[1]);
  return Math.max(.1, Math.min(10, (Math.max(...xs) - Math.min(...xs)) / Math.max(1, Math.max(...ys) - Math.min(...ys))));
}
