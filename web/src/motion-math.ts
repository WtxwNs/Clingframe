import { Matrix, solve } from 'ml-matrix';
import type { Surface } from './project';

export type MotionKeyframe = { frame: number; vertex: number; dx: number; dy: number };
const radius = 0.45;
function requireValue(condition: unknown, message: string): asserts condition {
  if (!condition) throw new Error(message);
}
const finite = (value: unknown): value is number => typeof value === 'number' && Number.isFinite(value);
function kernel(a: number[], b: number[]) {
  const r = Math.hypot(a[0] - b[0], a[1] - b[1]) / radius;
  return r >= 1 ? 0 : (1 - r) ** 4 * (4 * r + 1);
}
function geometry(base: Surface, points: number[][], frame: number) {
  requireValue(points.length === base.uv.length && points.every(p => Array.isArray(p) && p.length === 2 && p.every(finite)), `Invalid coordinates at frame ${frame}.`);
  base.triangles.forEach(([ia, ib, ic], triangle) => {
    const a = points[ia], b = points[ib], c = points[ic];
    const area2 = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
    requireValue(Number.isFinite(area2) && area2 > 1e-8, `Motion folds or degenerates at frame ${frame}, triangle ${triangle}.`);
  });
}
function prepare(base: Surface, referenceFrame: number, keyframes: MotionKeyframe[]) {
  requireValue(base && Array.isArray(base.vertices) && base.vertices.length > 0, 'Motion requires tracked frames.');
  requireValue(Number.isInteger(referenceFrame) && referenceFrame >= 0 && referenceFrame < base.vertices.length, 'Reference frame is out of range.');
  requireValue(Array.isArray(base.uv) && base.uv.length >= 3 && base.uv.every(p => Array.isArray(p) && p.length === 2 && p.every(n => finite(n) && n >= 0 && n <= 1)), 'Invalid UV coordinates.');
  requireValue(Array.isArray(base.triangles) && base.triangles.length > 0 && base.triangles.every(t => Array.isArray(t) && t.length === 3 && t.every(i => Number.isInteger(i) && i >= 0 && i < base.uv.length)), 'Invalid triangle indices.');
  base.vertices.forEach((points, frame) => geometry(base, points, frame));
  requireValue(Array.isArray(keyframes), 'Motion keyframes must be an array.');
  const curves = new Map<number, MotionKeyframe[]>();
  const seen = new Set<string>();
  for (const key of keyframes) {
    requireValue(key && Number.isInteger(key.frame) && key.frame >= 0 && key.frame < base.vertices.length && Number.isInteger(key.vertex) && key.vertex >= 0 && key.vertex < base.uv.length && finite(key.dx) && finite(key.dy), 'Motion keyframe has an invalid frame, vertex or displacement.');
    const id = `${key.frame}:${key.vertex}`;
    requireValue(!seen.has(id), `Duplicate motion keyframe at frame ${key.frame}, vertex ${key.vertex}.`);
    seen.add(id);
    requireValue(key.frame !== referenceFrame || (key.dx === 0 && key.dy === 0), 'The reference frame must keep zero displacement.');
    if (!curves.has(key.vertex)) curves.set(key.vertex, []);
    curves.get(key.vertex)!.push({ ...key });
    requireValue(curves.size <= 32, 'Motion supports at most 32 control vertices.');
  }
  for (const [vertex, curve] of curves) {
    if (!curve.some(k => k.frame === referenceFrame)) curve.push({ frame: referenceFrame, vertex, dx: 0, dy: 0 });
    curve.sort((a, b) => a.frame - b.frame);
  }
  const controls = [...curves.keys()];
  const matrix = controls.length ? new Matrix(controls.map(a => controls.map(b => kernel(base.uv[a], base.uv[b])))) : null;
  return { curves, controls, matrix };
}
function displacement(curve: MotionKeyframe[], frame: number): number[] {
  if (frame <= curve[0].frame) return [curve[0].dx, curve[0].dy];
  const last = curve[curve.length - 1];
  if (frame >= last.frame) return [last.dx, last.dy];
  const right = curve.findIndex(k => k.frame > frame);
  const a = curve[right - 1], b = curve[right], t = (frame - a.frame) / (b.frame - a.frame);
  return [a.dx * (1 - t) + b.dx * t, a.dy * (1 - t) + b.dy * t];
}
function renderFrame(base: Surface, referenceFrame: number, prepared: ReturnType<typeof prepare>, frame: number): number[][] {
  const { controls, curves, matrix } = prepared;
  if (!matrix || frame === referenceFrame) return base.vertices[frame].map(point => [...point]);
  const targets = controls.map(vertex => displacement(curves.get(vertex)!, frame));
  // 零约束顶点也参与求解，保证其它控制点不会移动这些锚点。
  const weights = solve(matrix, new Matrix(targets));
  const points = base.vertices[frame].map((point, vertex) => {
    const delta = [0, 0];
    controls.forEach((control, index) => {
      const value = kernel(base.uv[vertex], base.uv[control]);
      delta[0] += value * weights.get(index, 0); delta[1] += value * weights.get(index, 1);
    });
    return [point[0] + delta[0], point[1] + delta[1]];
  });
  controls.forEach((vertex, index) => {
    requireValue(Math.hypot(points[vertex][0] - base.vertices[frame][vertex][0] - targets[index][0], points[vertex][1] - base.vertices[frame][vertex][1] - targets[index][1]) <= 1e-6, `Unstable motion constraints at frame ${frame}, vertex ${vertex}.`);
  });
  geometry(base, points, frame);
  return points;
}
export function applyMotion(base: Surface, referenceFrame: number, keyframes: MotionKeyframe[]): Surface {
  const prepared = prepare(base, referenceFrame, keyframes);
  return { ...base, vertices: base.vertices.map((_, frame) => renderFrame(base, referenceFrame, prepared, frame)) };
}
export function previewMotionFrame(base: Surface, referenceFrame: number, keyframes: MotionKeyframe[], frame: number): number[][] {
  requireValue(Number.isInteger(frame) && frame >= 0 && frame < base.vertices.length, 'Preview frame is out of range.');
  return renderFrame(base, referenceFrame, prepare(base, referenceFrame, keyframes), frame);
}
