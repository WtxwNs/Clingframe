import { previewMotionFrame, type MotionKeyframe } from './motion-math';
import { withMotion, type Project } from './project';

type MotionBindings = {
  canvas: HTMLCanvasElement;
  getProject: () => Project | undefined;
  getFrame: () => number;
  pause: () => void;
  seek: (frame: number) => Promise<void>;
  commit: (project: Project) => void;
  preview: (frame?: number, positions?: number[][]) => void;
  active: (value: boolean) => void;
};

export function mountMotion(bindings: MotionBindings) {
  const toggle = document.createElement('button');
  toggle.className = 'pill-button'; toggle.textContent = 'Correct motion'; toggle.disabled = true;
  document.querySelector('.view-options')!.prepend(toggle);
  const overlay = document.createElement('canvas');
  overlay.className = 'motion-overlay'; overlay.hidden = true;
  overlay.setAttribute('aria-label', 'Motion correction handles. Drag a tracked vertex to correct its position on this frame.');
  bindings.canvas.parentElement!.append(overlay);
  const context = overlay.getContext('2d');
  if (!context) throw new Error('The browser could not create motion correction controls.');
  const panel = document.createElement('section');
  panel.className = 'motion-panel'; panel.hidden = true;
  panel.innerHTML = `<span class="eyebrow">CORRECT THE MOTION</span><h2>Keep it in place.</h2><p>Pause on a frame and drag a surface point back onto its real position.</p><div class="motion-current"><strong data-id="frame"></strong><span data-id="point">Select a point</span></div><div class="motion-frame-actions"><button data-id="previous" class="quiet-button" aria-label="Previous video frame">← Frame</button><button data-id="next" class="quiet-button" aria-label="Next video frame">Frame →</button></div><p class="motion-help" data-id="help"></p><div class="motion-history"><button data-id="undo" class="quiet-button">Undo</button><button data-id="redo" class="quiet-button">Redo</button></div><button data-id="remove" class="quiet-button motion-remove">Remove point keyframe</button><div class="section-heading"><span>CORRECTION FRAMES</span><span data-id="count">0</span></div><div data-id="keyframes" class="motion-keyframes"></div><p class="field-note">Corrections blend between edited frames and hold after the last edit. Nearby surface points move smoothly with the selected point. The reference frame stays fixed.</p><button data-id="clear" class="text-button">Clear all corrections</button><p data-id="error" class="motion-error" role="alert" hidden></p>`;
  document.querySelector('.inspector-bottom')!.before(panel);
  const el = <T extends HTMLElement = HTMLElement>(id: string) => panel.querySelector<T>(`[data-id="${id}"]`)!;
  let active = false, busy = false;
  let selected = -1;
  let undo: MotionKeyframe[][] = [], redo: MotionKeyframe[][] = [];
  let dragging: { frame: number; vertex: number; draft?: MotionKeyframe[]; positions?: number[][]; changed: boolean; ready: boolean } | undefined;
  let lastFrame = -1;
  const keys = () => bindings.getProject()?.motion?.keyframes || [];
  const clone = (items: MotionKeyframe[]) => items.map(key => ({ ...key }));
  function error(reason: unknown) { el('error').textContent = reason instanceof Error ? reason.message : String(reason); el('error').hidden = false; }
  function fit() {
    const rect = overlay.getBoundingClientRect();
    const scale = Math.min(rect.width / overlay.width, rect.height / overlay.height);
    return { scale, x: rect.left + (rect.width - overlay.width * scale) / 2, y: rect.top + (rect.height - overlay.height * scale) / 2 };
  }
  function point(event: PointerEvent): number[] {
    const { scale, x, y } = fit();
    return [(event.clientX - x) / scale, (event.clientY - y) / scale];
  }
  function update() {
    const project = bindings.getProject();
    const frame = bindings.getFrame();
    toggle.disabled = busy || !project;
    for (const button of panel.querySelectorAll<HTMLButtonElement>('button')) button.disabled = busy || !project;
    el<HTMLButtonElement>('previous').disabled ||= frame <= 0;
    el<HTMLButtonElement>('next').disabled ||= !project || frame >= project.manifest.frame_count - 1;
    el<HTMLButtonElement>('undo').disabled ||= undo.length === 0;
    el<HTMLButtonElement>('redo').disabled ||= redo.length === 0;
    el<HTMLButtonElement>('remove').disabled ||= !keys().some(key => key.frame === frame && key.vertex === selected);
    el<HTMLButtonElement>('clear').disabled ||= keys().length === 0;
    el('frame').textContent = `FRAME ${String(frame + 1).padStart(3, '0')}`;
    el('point').textContent = selected >= 0 ? `POINT ${selected + 1}` : 'Select a point';
    el('help').textContent = frame === project?.manifest.reference_frame ? 'Reference frame: its surface position is fixed. Choose another frame to correct motion.' : 'Drag a point to add a correction on this frame. The complete motion is checked when you release it.';
    el('count').textContent = String(keys().length);
    const frames = [...new Set(keys().map(key => key.frame))].sort((a, b) => a - b);
    el('keyframes').replaceChildren(...frames.map(value => {
      const button = document.createElement('button'); button.className = 'pill-button'; button.textContent = `Frame ${value + 1}`;
      button.classList.toggle('active', value === frame); button.disabled = busy;
      button.addEventListener('click', () => { bindings.pause(); void bindings.seek(value).catch(error); });
      return button;
    }));
    if (!frames.length) el('keyframes').textContent = 'Your correction frames appear here.';
  }
  function draw(frame = bindings.getFrame()) {
    if (!active) return;
    const project = bindings.getProject();
    if (!project) return;
    if (overlay.width !== project.manifest.width || overlay.height !== project.manifest.height) { overlay.width = project.manifest.width; overlay.height = project.manifest.height; }
    const ctx = context!;
    ctx.clearRect(0, 0, overlay.width, overlay.height);
    const scale = fit().scale;
    if (!(scale > 0)) return;
    const points = dragging?.frame === frame && dragging.positions ? dragging.positions : project.surface.vertices[frame];
    points.forEach(([x, y], index) => {
      ctx.beginPath(); ctx.arc(x, y, (index === selected ? 6 : 3.5) / scale, 0, Math.PI * 2);
      ctx.fillStyle = index === selected ? '#f7aa49' : keys().some(key => key.vertex === index && key.frame === frame) ? '#a8dfb4' : '#f5eee0';
      ctx.fill(); ctx.strokeStyle = '#171815'; ctx.lineWidth = 1.5 / scale; ctx.stroke();
    });
    if (frame !== lastFrame) { lastFrame = frame; update(); }
  }
  function cancelDrag() {
    dragging = undefined; bindings.preview(); draw();
  }
  function commit(next: MotionKeyframe[], remember = true) {
    const project = bindings.getProject();
    if (!project) return;
    const corrected = withMotion(project, next);
    if (remember) { undo.push(clone(keys())); if (undo.length > 50) undo.shift(); redo = []; }
    dragging = undefined; bindings.preview(); bindings.commit(corrected);
    el('error').hidden = true; update(); draw();
  }
  function setActive(value: boolean) {
    active = value; cancelDrag();
    toggle.classList.toggle('active', active); overlay.hidden = !active; panel.hidden = !active;
    document.getElementById('design-controls')!.hidden = active;
    if (active) bindings.pause();
    bindings.active(active); update(); draw();
  }
  toggle.addEventListener('click', () => { if (!busy && bindings.getProject()) setActive(!active); });
  overlay.addEventListener('pointerdown', event => {
    const project = bindings.getProject();
    if (!active || busy || !project) return;
    bindings.pause();
    const frame = bindings.getFrame(), target = point(event), radius = 14 / fit().scale;
    let nearest = -1, distance = radius;
    project.surface.vertices[frame].forEach(([x, y], vertex) => { const d = Math.hypot(x - target[0], y - target[1]); if (d < distance) { distance = d; nearest = vertex; } });
    selected = nearest; update(); draw();
    if (nearest < 0 || frame === project.manifest.reference_frame) return;
    const captured = { frame, vertex: nearest, changed: false, ready: false };
    dragging = captured;
    overlay.setPointerCapture(event.pointerId);
    el('error').hidden = true;
    void bindings.seek(frame).then(() => { if (dragging === captured) { captured.ready = true; draw(); } }).catch(reason => { if (dragging === captured) { cancelDrag(); error(reason); } });
  });
  overlay.addEventListener('pointermove', event => {
    if (!dragging?.ready || busy) return;
    const project = bindings.getProject()!;
    const base = project.originalSurface || project.surface;
    const target = point(event), origin = base.vertices[dragging.frame][dragging.vertex];
    const next = keys().filter(key => key.frame !== dragging!.frame || key.vertex !== dragging!.vertex);
    next.push({ frame: dragging.frame, vertex: dragging.vertex, dx: target[0] - origin[0], dy: target[1] - origin[1] });
    try {
      const positions = previewMotionFrame(base, project.manifest.reference_frame, next, dragging.frame);
      dragging.draft = next; dragging.positions = positions; dragging.changed = true;
      el('error').hidden = true;
      bindings.preview(dragging.frame, positions); draw();
    } catch (reason) { dragging.draft = undefined; dragging.positions = undefined; bindings.preview(); error(reason); draw(); }
  });
  overlay.addEventListener('pointerup', () => {
    const next = dragging?.changed ? dragging.draft : undefined;
    dragging = undefined;
    if (next) { try { commit(next); } catch (reason) { bindings.preview(); error(reason); draw(); } }
    else { bindings.preview(); draw(); }
  });
  overlay.addEventListener('pointercancel', cancelDrag);
  el('previous').addEventListener('click', () => { bindings.pause(); void bindings.seek(bindings.getFrame() - 1).catch(error); });
  el('next').addEventListener('click', () => { bindings.pause(); void bindings.seek(bindings.getFrame() + 1).catch(error); });
  const undoMotion = () => {
    if (!undo.length || busy) return;
    try { const previous = undo[undo.length - 1]; const current = clone(keys()); commit(previous, false); undo.pop(); redo.push(current); update(); } catch (reason) { error(reason); }
  };
  const redoMotion = () => {
    if (!redo.length || busy) return;
    try { const next = redo[redo.length - 1]; const current = clone(keys()); commit(next, false); redo.pop(); undo.push(current); update(); } catch (reason) { error(reason); }
  };
  el('undo').addEventListener('click', undoMotion); el('redo').addEventListener('click', redoMotion);
  el('remove').addEventListener('click', () => { try { commit(keys().filter(key => key.frame !== bindings.getFrame() || key.vertex !== selected)); } catch (reason) { error(reason); } });
  el('clear').addEventListener('click', () => { try { commit([]); } catch (reason) { error(reason); } });
  document.addEventListener('keydown', event => {
    if (!active || busy || !(event.ctrlKey || event.metaKey) || event.key.toLowerCase() !== 'z' || (event.target instanceof HTMLElement && ['INPUT', 'TEXTAREA', 'SELECT'].includes(event.target.tagName))) return;
    event.preventDefault(); if (event.shiftKey) redoMotion(); else undoMotion();
  });
  window.addEventListener('resize', () => draw());
  return {
    draw,
    get active() { return active; },
    get dragging() { return !!dragging; },
    cancelDrag,
    setActive,
    setBusy(value: boolean) { busy = value; if (busy) cancelDrag(); update(); },
    reset() { selected = -1; undo = []; redo = []; lastFrame = -1; setActive(false); },
  };
}

export type MotionUi = ReturnType<typeof mountMotion>;
