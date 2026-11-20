import './style.css';
import { frameAt, initialEditor, initialLayer, readProject, saveProject, surfaceAspect, type DesignLayer, type Project } from './project';
import { SurfaceRenderer } from './renderer';
import { exportProjectVideo } from './export';
import { decodeMasks, type MaskFrames } from './masks';
import { mountAuthor } from './author';
import { mountMotion, type MotionUi } from './motion-ui';
import { distribution, exampleUrl } from './distribution';
import { sourceCreditText } from './source-credit';

const icons = {
  play: '<svg viewBox="0 0 24 24"><path d="m8 5 11 7-11 7z"/></svg>',
  pause: '<svg viewBox="0 0 24 24"><path d="M8 5v14M16 5v14"/></svg>',
  upload: '<svg viewBox="0 0 24 24"><path d="M12 16V3m-5 5 5-5 5 5M4 15v5h16v-5"/></svg>',
  arrow: '<svg viewBox="0 0 24 24"><path d="M4 12h15m-6-6 6 6-6 6"/></svg>',
  save: '<svg viewBox="0 0 24 24"><path d="M12 3v13m-5-5 5 5 5-5M4 17v4h16v-4"/></svg>',
  grid: '<svg viewBox="0 0 24 24"><path d="M3 3h18v18H3zM3 9h18M3 15h18M9 3v18M15 3v18"/></svg>',
  image: '<svg viewBox="0 0 24 24"><path d="M3 3h18v18H3zM3 17l6-6 4 4 3-3 5 5"/><circle cx="16" cy="8" r="1.5"/></svg>',
};

document.querySelector<HTMLDivElement>('#app')!.innerHTML = `
  <header class="topbar">
    <a class="brand" href="./" aria-label="Clingframe home"><span class="brand-symbol"><i></i><i></i><i></i></span>clingframe<span class="alpha">LOCAL STUDIO</span></a>
    <div class="project-heading"><span class="live-dot"></span><span id="project-name">Untitled surface</span><span id="project-status">NO PROJECT OPEN</span></div>
    <div class="top-actions"><button id="open-project" class="quiet-button">${icons.upload}Open project</button><button id="save-project" class="quiet-button" disabled>${icons.save}Save project</button><button id="export-video" class="primary-button" disabled>Export video${icons.arrow}</button></div>
  </header>
  <main class="workspace">
    <aside class="library">
      <div class="panel-title">YOUR CANVAS<span>01</span></div>
      <div class="source-card"><div class="source-thumbnail" id="source-thumbnail"><span>VIDEO<br>SURFACE</span></div><div class="source-caption"><strong id="source-name">Open a surface project</strong><span id="source-details">Your video. Your design.</span></div></div>
      <div class="section-heading"><span>DESIGN LAYER</span><span class="layer-count">01</span></div>
      <button id="text-tab" class="layer-button active" disabled><span class="type-icon">Aa</span><span><strong>Text</strong><small>Words that move with it</small></span><i></i></button>
      <button id="image-tab" class="layer-button" disabled><span class="image-icon">${icons.image}</span><span><strong>Artwork</strong><small>Your logo or transparent PNG</small></span><i></i></button>
      <div class="library-note"><span class="small-star">✳</span><p>One surface.<br>Every version of your idea.</p><small>Replace the design. Keep the motion.</small></div>
      <div class="local-note"><span class="local-dot"></span>Editing stays in your browser</div>
    </aside>
    <section class="stage-column">
      <div class="stage-toolbar"><div><span class="eyebrow">SURFACE STUDIO</span><h1>Make it belong.</h1></div><div class="view-options"><button id="compare" class="pill-button" disabled>Original</button><button id="show-grid" class="icon-button" title="Show tracked surface mesh" aria-label="Show tracked surface mesh" disabled>${icons.grid}</button></div></div>
      <div class="stage" id="drop-zone">
        <div class="stage-corner tl"></div><div class="stage-corner tr"></div><div class="stage-corner bl"></div><div class="stage-corner br"></div>
        <canvas id="preview" hidden aria-label="Video with your design attached to the tracked surface"></canvas>
        <div class="empty-state" id="empty-state"><div class="empty-label">DESIGN / IN MOTION</div><h2>Your design.<br><em>Part of the scene.</em></h2><p>Open a tracked video surface.<br>Add your artwork and make it move.</p><button id="empty-open" class="primary-button">${icons.upload}Open surface project</button><span class="drop-hint">or drop a Clingframe ZIP here</span><div class="empty-steps"><span>01 / OPEN</span><span>02 / CREATE</span><span>03 / EXPORT</span></div></div>
        <div class="loading-state" id="loading-state" hidden><span class="spinner"></span><strong id="loading-message">Opening your project</strong></div>
        <div class="stage-caption" id="stage-caption" hidden><span class="caption-dot"></span><span id="tracking-label">SURFACE ATTACHED</span><span id="frame-confidence"></span></div>
        <div class="original-badge" id="original-badge" hidden>ORIGINAL FOOTAGE</div>
      </div>
      <div class="transport"><button id="play" class="play-button" aria-label="Play video" disabled>${icons.play}</button><div class="time-readout"><span id="current-time">00:00.00</span><span>/</span><span id="duration">00:00.00</span></div><div class="timeline"><input id="seek" type="range" min="0" max="1" value="0" step="0.001" aria-label="Video position" disabled><div class="timeline-ruler"><span>START</span><span id="frame-label">FRAME —</span><span>END</span></div></div><button id="loop" class="pill-button active" disabled>Loop</button></div>
      <div class="stage-footer"><span id="video-metadata">SOURCE FOOTAGE + TRACKED SURFACE</span><span id="occlusion-status">OPEN A PROJECT TO BEGIN</span></div>
      <div class="notice" id="notice" role="status" hidden><span id="notice-text"></span><button id="dismiss-notice" aria-label="Dismiss message">×</button></div>
      <div class="export-progress" id="export-progress" hidden><div><strong>Rendering your video</strong><span id="export-percent">0%</span></div><progress id="export-meter" max="1" value="0"></progress><div><small id="export-detail">Every source frame · original audio preserved</small><button id="cancel-export">Cancel export</button></div></div>
    </section>
    <aside class="inspector"><div class="panel-title">MAKE IT YOURS<span>02</span></div>
      <fieldset id="design-controls" disabled>
        <section class="control-section" id="text-controls"><div class="section-heading"><span>YOUR WORDS</span><span class="detail-label">EDITABLE TEXT</span></div><textarea id="design-text" rows="3" maxlength="10000" spellcheck="false" aria-label="Design text">MAKE\nYOUR MARK.</textarea><label class="select-label">Typeface<select id="font"><option value="sans">Studio Sans / Bold</option><option value="serif">Editorial / Serif</option><option value="mono">Workshop / Mono</option></select></label></section>
        <section class="control-section" id="image-controls" hidden><div class="section-heading"><span>YOUR ARTWORK</span></div><button id="choose-artwork" class="upload-artwork">${icons.image}<strong>Choose an image</strong><small>PNG, JPEG or WebP · up to 50 MB</small></button><p class="field-note" id="artwork-name">Transparent artwork keeps the original surface visible.</p></section>
        <section class="control-section"><div class="section-heading"><span>APPEARANCE</span></div><div class="color-row"><label>Ink<input id="ink" type="color" value="#f5eee0" aria-label="Text color"></label><label>Background<select id="background"><option value="transparent">Transparent</option><option value="#171815">Charcoal</option><option value="#f5eee0">Ivory</option><option value="#f7aa49">Amber</option></select></label></div><label class="select-label">Blend mode<select id="blend"><option value="normal">Normal</option><option value="multiply">Multiply</option><option value="screen">Screen</option></select></label><label class="slider-label"><span>Opacity<output id="opacity-value">100%</output></span><input id="opacity" type="range" min="0" max="1" step="0.01" value="1"></label></section>
        <section class="control-section"><div class="section-heading"><span>ON THE SURFACE</span><button id="reset-transform" class="text-button">Reset</button></div><label class="slider-label"><span>Size<output id="scale-value">80%</output></span><input id="scale" type="range" min="0.05" max="2" step="0.01" value="0.8"></label><div class="number-pair"><label>Horizontal<input id="position-x" type="number" min="-100" max="200" step="1" value="50"><small>%</small></label><label>Vertical<input id="position-y" type="number" min="-100" max="200" step="1" value="50"><small>%</small></label></div><label class="slider-label"><span>Rotation<output id="rotation-value">0°</output></span><input id="rotation" type="range" min="-180" max="180" step="1" value="0"></label><p class="field-note">Placement follows the surface coordinates throughout the video.</p></section>
        <section class="control-section tracking-controls"><div class="section-heading"><span>TRACKING</span></div><label class="slider-label"><span>Hide uncertain points<output id="confidence-value">30%</output></span><input id="confidence" type="range" min="0" max="0.95" step="0.05" value="0.3"></label><p class="field-note">Higher values fade more of the artwork where the track is uncertain.</p></section>
      </fieldset>
      <div class="inspector-bottom"><span>CLINGFRAME</span><span>DESIGNED TO STICK.</span></div>
    </aside>
  </main>
  <input id="project-file" type="file" accept=".zip,.clingframe" hidden>
  <input id="artwork-file" type="file" accept="image/png,image/jpeg,image/webp" hidden>
`;

function element<T extends HTMLElement>(id: string): T {
  const result = document.getElementById(id);
  if (!result) throw new Error(`Missing interface element: ${id}`);
  return result as T;
}

window.addEventListener('error', event => report(event.error || new Error(event.message)));

function createVideo() {
  const media = document.createElement('video');
  if (typeof media.requestVideoFrameCallback !== 'function') throw new Error('This editor requires a browser with requestVideoFrameCallback for frame-accurate surface playback. Update Chrome, Edge, Firefox or Safari.');
  media.muted = true; media.playsInline = true; media.loop = true; media.preload = 'auto';
  return media;
}

let video = createVideo();
let occlusion: MaskFrames | undefined;
let project: Project | undefined;
let state = initialEditor();
let artworks: Record<string, ImageBitmap> = {};
let artworkBytes: Record<string, Uint8Array> = {};
let artworkTarget: string | undefined;
let objectUrls: string[] = [];
let dirty = false;
let grid = false;
let original = false;
let busy = false;
let exporting = false;
let cancelExport: (() => void) | undefined;
let previewMuted = true;
let presentedTime = 0;
let motion: MotionUi | undefined;
const canvas = element<HTMLCanvasElement>('preview');
const renderer = new SurfaceRenderer(canvas);
const texture = document.createElement('canvas');
const layerTexture = document.createElement('canvas');
const layerList = document.createElement('div');
layerList.className = 'design-layers';
element('text-tab').before(layerList);
element('text-tab').classList.remove('active');
element('text-tab').querySelector('strong')!.textContent = 'Add text';
element('image-tab').querySelector('strong')!.textContent = 'Add artwork';
const seek = element<HTMLInputElement>('seek');
const controls = element<HTMLFieldSetElement>('design-controls');
const soundButton = document.createElement('button');
soundButton.id = 'sound'; soundButton.className = 'pill-button'; soundButton.textContent = 'Sound off'; soundButton.disabled = true;
element('loop').before(soundButton);
const sourceCreditButton = document.createElement('button');
sourceCreditButton.id = 'source-credit'; sourceCreditButton.className = 'text-button';
sourceCreditButton.textContent = 'Source credit'; sourceCreditButton.hidden = true;
document.querySelector('.stage-footer')!.append(sourceCreditButton);
const sourceCreditDialog = document.createElement('dialog');
sourceCreditDialog.className = 'license-dialog source-credit-dialog'; sourceCreditDialog.setAttribute('aria-labelledby', 'source-credit-heading');
const sourceCreditHeading = document.createElement('h2'); sourceCreditHeading.id = 'source-credit-heading'; sourceCreditHeading.textContent = 'Source credit';
const sourceCreditContent = document.createElement('pre');
const closeSourceCredit = document.createElement('button');
closeSourceCredit.className = 'quiet-button'; closeSourceCredit.textContent = 'Close source credit';
const saveSourceCredit = document.createElement('button');
saveSourceCredit.className = 'quiet-button'; saveSourceCredit.textContent = 'Save source credit';
const sourceCreditActions = document.createElement('div'); sourceCreditActions.append(saveSourceCredit, closeSourceCredit);
sourceCreditDialog.append(sourceCreditHeading, sourceCreditActions, sourceCreditContent); document.body.append(sourceCreditDialog);
sourceCreditButton.addEventListener('click', () => sourceCreditDialog.showModal());
closeSourceCredit.addEventListener('click', () => sourceCreditDialog.close());
saveSourceCredit.addEventListener('click', () => {
  if (project?.files['SOURCE.txt'] === undefined) return;
  download(project.files['SOURCE.txt'] as BlobPart, `${fileName()}-SOURCE.txt`, 'text/plain;charset=utf-8');
});

function notice(message: string, error = false) {
  element('notice-text').textContent = message;
  element('notice').classList.toggle('error', error);
  element('notice').hidden = false;
}

function report(error: unknown) {
  notice(error instanceof Error ? error.message : String(error), true);
  console.error(error);
}

function setBusy(value: boolean, message = 'Opening your project') {
  busy = value;
  motion?.setBusy(value);
  controls.disabled = value || !project || !selectedLayer();
  refreshLayers();
  for (const id of ['save-project', 'export-video', 'text-tab', 'image-tab', 'play', 'show-grid', 'compare', 'loop', 'sound']) element<HTMLButtonElement>(id).disabled = value || !project;
  for (const id of ['open-project', 'empty-open', 'create-surface', 'empty-create', 'try-surface', 'try-paper-surface', 'try-garment']) element<HTMLButtonElement>(id).disabled = value;
  seek.disabled = value || !project;
  const sampleArtwork = document.getElementById('sample-artwork') as HTMLButtonElement | null;
  if (sampleArtwork) sampleArtwork.disabled = value || !project;
  element('loading-state').hidden = !value || exporting;
  element('loading-message').textContent = message;
}

function timeLabel(seconds: number) {
  return `${String(Math.floor(seconds / 60)).padStart(2, '0')}:${(seconds % 60).toFixed(2).padStart(5, '0')}`;
}

function download(bytes: BlobPart, name: string, type: string) {
  const url = URL.createObjectURL(new Blob([bytes], { type }));
  const anchor = document.createElement('a'); anchor.href = url; anchor.download = name;
  anchor.click(); setTimeout(() => URL.revokeObjectURL(url), 10000);
}

function fileName() { return (project?.manifest.name || 'clingframe').replace(/[^a-z0-9_-]+/gi, '-').replace(/^-|-$/g, '') || 'clingframe'; }

function loaded(media: HTMLVideoElement, url: string) {
  return new Promise<void>((resolve, reject) => {
    const timer = setTimeout(() => { clean(); reject(new Error('The video did not load within 30 seconds. Check that the project contains a browser-compatible MP4 or WebM.')); }, 30000);
    const clean = () => { clearTimeout(timer); media.removeEventListener('loadeddata', success); media.removeEventListener('error', failure); };
    const success = () => { clean(); resolve(); };
    const failure = () => { clean(); reject(new Error('The video cannot be decoded by this browser. Use H.264 MP4 or a supported WebM source when compiling the project.')); };
    media.addEventListener('loadeddata', success, { once: true }); media.addEventListener('error', failure, { once: true });
    media.src = url; media.load();
  });
}

function seekTo(media: HTMLVideoElement, time: number) {
  if (Math.abs(media.currentTime - time) < .0001 && media.readyState >= 2) return Promise.resolve();
  return new Promise<void>((resolve, reject) => {
    const timer = setTimeout(() => { media.removeEventListener('seeked', done); reject(new Error('The video could not seek to the requested frame.')); }, 10000);
    const done = () => { clearTimeout(timer); if (media === video) presentedTime = media.currentTime; dirty = true; resolve(); };
    media.addEventListener('seeked', done, { once: true }); media.currentTime = time;
  });
}

async function importProject(file: File) {
  if (busy) return;
  setBusy(true);
  video.pause();
  const urls: string[] = [];
  const candidate = createVideo();
  let mask: HTMLVideoElement | undefined;
  let maskFrames: MaskFrames | undefined;
  const nextArtworks: Record<string, ImageBitmap> = {};
  let committed = false;
  try {
    const next = readProject(new Uint8Array(await file.arrayBuffer()));
    const creditText = sourceCreditText(next);
    const urlFor = (path: string) => {
      const url = URL.createObjectURL(new Blob([next.files[path] as BlobPart], { type: path.endsWith('.webm') ? 'video/webm' : 'video/mp4' }));
      urls.push(url); return url;
    };
    await loaded(candidate, urlFor(next.manifest.source));
    if (candidate.videoWidth !== next.manifest.width || candidate.videoHeight !== next.manifest.height) throw new Error('The source video dimensions do not match manifest.json. Recompile the surface project from this source video.');
    if (!Number.isFinite(candidate.duration) || candidate.duration <= 0) throw new Error('The source video has no finite duration.');
    if (Math.abs(candidate.duration - next.manifest.frame_count / next.manifest.fps) > Math.max(.5, 2 / next.manifest.fps)) throw new Error('The source video duration and tracked frame count do not match.');
    if (next.manifest.occlusion) {
      mask = createVideo();
      await loaded(mask, urlFor(next.manifest.occlusion));
      if (Math.abs(mask.duration - candidate.duration) > Math.max(.5, 2 / next.manifest.fps)) throw new Error('The foreground mask duration does not match the source video.');
      if (mask.videoWidth !== next.manifest.width || mask.videoHeight !== next.manifest.height) throw new Error('The foreground mask dimensions do not match the source video.');
      maskFrames = await decodeMasks(mask, next.manifest, completed => { element('loading-message').textContent = `Preparing foreground masks ${completed} / ${next.manifest.frame_count}`; });
      mask.removeAttribute('src'); mask.load();
    }
    let decodedPixels = 0;
    for (const [path, bytes] of Object.entries(next.assets)) {
      const bitmap = await createImageBitmap(new Blob([bytes as BlobPart], { type: 'image/png' }));
      nextArtworks[path] = bitmap; decodedPixels += bitmap.width * bitmap.height;
      if (bitmap.width > 8192 || bitmap.height > 8192 || decodedPixels > 64 * 1024 * 1024) throw new Error('Project artwork exceeds the browser limit: 8192 pixels per side and 64 megapixels across all images. Resize the artwork before importing.');
    }
    renderer.setProject(next);
    video.removeAttribute('src'); video.load();
    video = candidate; presentedTime = 0; bindVideoEvents(video); video.muted = previewMuted;
    objectUrls.forEach(URL.revokeObjectURL); objectUrls = urls;
    Object.values(artworks).forEach(bitmap => bitmap.close()); artworks = nextArtworks; artworkBytes = { ...next.assets };
    occlusion = maskFrames; project = next; state = structuredClone(next.editor);
    sourceCreditContent.textContent = creditText ?? '';
    sourceCreditButton.hidden = creditText === undefined;
    committed = true;
    syncControls(); renderArtwork(); playbackUi();
    motion?.reset();
    element('loop').classList.add('active');
    element('empty-state').hidden = true; canvas.hidden = false;
    element('stage-caption').hidden = false;
    element('project-name').textContent = next.manifest.name || file.name.replace(/\.(clingframe\.)?zip$/i, '');
    element('project-status').textContent = 'SURFACE READY';
    element('source-name').textContent = next.manifest.name || 'Tracked video';
    element('source-details').textContent = `${next.manifest.width} × ${next.manifest.height} · ${timeLabel(video.duration)}`;
    element('video-metadata').textContent = `${next.manifest.width} × ${next.manifest.height} / ${next.manifest.fps} FPS / ${next.surface.uv.length} SURFACE POINTS`;
    element('occlusion-status').textContent = mask ? 'FOREGROUND OCCLUSION INCLUDED' : 'NO FOREGROUND OCCLUSION DATA';
    element('duration').textContent = timeLabel(video.duration); seek.max = String(video.duration);
    element('notice').hidden = true;
    const thumb = document.createElement('canvas'); thumb.width = 300; thumb.height = 180;
    thumb.getContext('2d')!.drawImage(video, 0, 0, thumb.width, thumb.height);
    element('source-thumbnail').replaceChildren(thumb);
    dirty = true;
  } finally {
    if (!committed) {
      candidate.removeAttribute('src'); candidate.load();
      mask?.removeAttribute('src'); mask?.load();
      urls.forEach(URL.revokeObjectURL); Object.values(nextArtworks).forEach(bitmap => bitmap.close());
    }
    setBusy(false);
  }
}

function selectedLayer() { return state.layers.find(layer => layer.id === state.selectedLayer); }

function refreshLayers() {
  layerList.replaceChildren();
  for (const layer of [...state.layers].reverse()) {
    const row = document.createElement('div'); row.className = 'design-layer'; row.classList.toggle('active', layer.id === state.selectedLayer);
    const select = document.createElement('button'); select.className = 'design-layer-select';
    const kind = document.createElement('span'); kind.className = 'design-layer-kind'; kind.textContent = layer.kind === 'text' ? 'Aa' : '▧';
    const label = document.createElement('span'); label.textContent = layer.kind === 'text' ? layer.text.replace(/\n/g, ' ').slice(0, 24) || 'Empty text' : layer.name;
    select.append(kind, label); select.disabled = busy || !project;
    select.addEventListener('click', () => { state.selectedLayer = layer.id; motion?.setActive(false); syncControls(); });
    row.append(select);
    const actions = document.createElement('div'); actions.className = 'design-layer-actions';
    const action = (text: string, description: string, callback: () => void, disabled = false) => {
      const button = document.createElement('button'); button.textContent = text; button.title = description; button.setAttribute('aria-label', `${description}: ${layer.name}`); button.disabled = busy || !project || disabled;
      button.addEventListener('click', callback); actions.append(button);
    };
    action(layer.visible ? '◉' : '○', layer.visible ? 'Hide layer' : 'Show layer', () => { layer.visible = !layer.visible; syncControls(); renderArtwork(); });
    const index = state.layers.indexOf(layer);
    const reorder = (offset: number) => { const target = index + offset; [state.layers[index], state.layers[target]] = [state.layers[target], state.layers[index]]; syncControls(); renderArtwork(); };
    action('↑', 'Move layer forward', () => reorder(1), index === state.layers.length - 1);
    action('↓', 'Move layer backward', () => reorder(-1), index === 0);
    action('×', 'Delete layer', () => {
      state.layers.splice(index, 1);
      if (layer.asset && !state.layers.some(item => item.asset === layer.asset)) { artworks[layer.asset]?.close(); delete artworks[layer.asset]; delete artworkBytes[layer.asset]; }
      if (state.selectedLayer === layer.id) state.selectedLayer = state.layers[Math.max(0, index - 1)]?.id || null;
      syncControls(); renderArtwork();
    });
    row.append(actions); layerList.append(row);
  }
  if (!state.layers.length) layerList.textContent = 'Add text or artwork to build your design.';
  document.querySelector('.layer-count')!.textContent = String(state.layers.length).padStart(2, '0');
}

function syncControls() {
  const layer = selectedLayer();
  controls.disabled = busy || !project || !layer;
  if (layer) {
    element<HTMLTextAreaElement>('design-text').value = layer.text;
    element<HTMLSelectElement>('font').value = layer.font;
    element<HTMLInputElement>('ink').value = layer.color;
    element<HTMLSelectElement>('background').value = layer.background;
    for (const name of ['opacity', 'scale', 'rotation'] as const) element<HTMLInputElement>(name).value = String(layer[name]);
    element<HTMLInputElement>('position-x').value = String(Math.round(layer.x * 100));
    element<HTMLInputElement>('position-y').value = String(Math.round(layer.y * 100));
    element('artwork-name').textContent = layer.kind === 'image' ? layer.name : 'Transparent artwork preserves the surface around your design.';
  }
  element<HTMLSelectElement>('blend').value = state.blend;
  element<HTMLInputElement>('confidence').value = String(state.confidence);
  element('text-controls').hidden = layer?.kind !== 'text'; element('image-controls').hidden = layer?.kind !== 'image';
  refreshLayers(); updateOutputs();
}

function updateOutputs() {
  const layer = selectedLayer();
  for (const name of ['opacity', 'scale'] as const) element(`${name}-value`).textContent = layer ? `${Math.round(layer[name] * 100)}%` : '—';
  element('confidence-value').textContent = `${Math.round(state.confidence * 100)}%`;
  element('rotation-value').textContent = layer ? `${Math.round(layer.rotation)}°` : '—';
}

function renderArtwork() {
  if (!project) return;
  const aspect = surfaceAspect(project);
  texture.width = aspect >= 1 ? 1536 : Math.round(1536 * aspect);
  texture.height = aspect >= 1 ? Math.round(1536 / aspect) : 1536;
  const context = texture.getContext('2d')!;
  context.clearRect(0, 0, texture.width, texture.height);
  layerTexture.width = texture.width; layerTexture.height = texture.height;
  const layerContext = layerTexture.getContext('2d')!;
  for (const layer of state.layers) {
    if (!layer.visible || layer.opacity === 0) continue;
    layerContext.clearRect(0, 0, texture.width, texture.height);
    if (layer.background !== 'transparent') { layerContext.fillStyle = layer.background; layerContext.fillRect(0, 0, texture.width, texture.height); }
    if (layer.kind === 'image') {
      const artwork = artworks[layer.asset!];
      if (!artwork) throw new Error(`Missing artwork for layer ${layer.name}. Reopen the saved project or replace its image.`);
      const ratio = Math.min(texture.width / artwork.width, texture.height / artwork.height);
      layerContext.drawImage(artwork, (texture.width - artwork.width * ratio) / 2, (texture.height - artwork.height * ratio) / 2, artwork.width * ratio, artwork.height * ratio);
    } else {
      const lines = layer.text.split('\n');
      const family = { sans: 'Arial, Helvetica, sans-serif', serif: 'Georgia, serif', mono: 'Consolas, monospace' }[layer.font];
      let size = texture.height / Math.max(2, lines.length * 1.2);
      layerContext.font = `800 ${size}px ${family}`;
      const longest = Math.max(1, ...lines.map(line => layerContext.measureText(line).width));
      size *= Math.min(1, texture.width * .94 / longest);
      layerContext.font = `800 ${size}px ${family}`; layerContext.textAlign = 'center'; layerContext.textBaseline = 'middle'; layerContext.fillStyle = layer.color;
      lines.forEach((line, index) => layerContext.fillText(line, texture.width / 2, texture.height / 2 + (index - (lines.length - 1) / 2) * size * 1.12));
    }
    context.save(); context.globalAlpha = layer.opacity;
    context.translate(texture.width * layer.x, texture.height * layer.y); context.rotate(layer.rotation * Math.PI / 180); context.scale(layer.scale, layer.scale);
    context.drawImage(layerTexture, -texture.width / 2, -texture.height / 2); context.restore();
  }
  renderer.updateArtwork(texture); dirty = true; updateOutputs();
}

async function importArtwork(file: File) {
  if (!project || busy) return;
  const target = state.layers.find(layer => layer.id === artworkTarget && layer.kind === 'image');
  if (!target && state.layers.length >= 32) throw new Error('A design supports up to 32 layers. Delete a layer before adding more artwork.');
  if (file.size > 50 * 1024 * 1024) throw new Error('Choose an artwork file smaller than 50 MB.');
  setBusy(true, 'Preparing your artwork');
  let bitmap: ImageBitmap | undefined;
  let committed = false;
  try {
    bitmap = await createImageBitmap(file);
    if (bitmap.width > 8192 || bitmap.height > 8192) throw new Error('Artwork must be at most 8192 pixels on each side. Resize the image and import it again.');
    const oldPath = target?.asset;
    const oldShared = oldPath && state.layers.some(layer => layer !== target && layer.asset === oldPath);
    const pixels = Object.entries(artworks).filter(([name]) => name !== oldPath || oldShared).reduce((sum, [, image]) => sum + image.width * image.height, bitmap.width * bitmap.height);
    if (pixels > 64 * 1024 * 1024) throw new Error('Artwork exceeds the 64 megapixel total decoded-image limit. Resize an image or remove a layer.');
    const normalized = document.createElement('canvas'); normalized.width = bitmap.width; normalized.height = bitmap.height;
    normalized.getContext('2d')!.drawImage(bitmap, 0, 0);
    const png = await new Promise<Blob>((resolve, reject) => normalized.toBlob(blob => blob ? resolve(blob) : reject(new Error('The browser could not encode this artwork as PNG.')), 'image/png'));
    const bytes = new Uint8Array(await png.arrayBuffer());
    const layer = target || initialLayer(crypto.randomUUID(), 'image');
    const path = `assets/${crypto.randomUUID()}.png`;
    artworks[path] = bitmap; artworkBytes[path] = bytes; layer.asset = path; layer.name = file.name.slice(0, 200);
    if (!target) state.layers.push(layer);
    if (oldPath && !oldShared) { artworks[oldPath]?.close(); delete artworks[oldPath]; delete artworkBytes[oldPath]; }
    committed = true;
    state.selectedLayer = layer.id; motion?.setActive(false); syncControls(); renderArtwork();
  } finally { if (!committed) bitmap?.close(); setBusy(false); }
}

function renderCurrentFrame() {
  if (project && !exporting) {
    renderer.render(video, state, occlusion, (grid || !!motion?.active) && !exporting, original && !exporting, presentedTime); dirty = false;
    seek.value = String(video.currentTime);
    element('current-time').textContent = timeLabel(video.currentTime);
    const frame = frameAt(presentedTime, project.manifest);
    motion?.draw(frame);
    element('frame-label').textContent = `FRAME ${String(frame + 1).padStart(3, '0')} / ${project.manifest.frame_count}`;
    const confidence = project.surface.confidence[frame];
    element('frame-confidence').textContent = `${Math.round(confidence.reduce((a, b) => a + b, 0) / confidence.length * 100)}% TRACK CONFIDENCE`;
  }
}

function draw() {
  if (dirty && video.paused) renderCurrentFrame();
  requestAnimationFrame(draw);
}

function playbackUi() {
  element('play').innerHTML = video.paused ? icons.play : icons.pause;
  element('play').setAttribute('aria-label', video.paused ? 'Play video' : 'Pause video');
}

async function togglePlayback() {
  if (!project || busy || motion?.dragging) return;
  if (!video.paused) video.pause();
  else await video.play();
}

async function exportVideo() {
  if (!project || busy) return;
  video.pause();
  const controller = new AbortController();
  const cancelButton = element<HTMLButtonElement>('cancel-export');
  cancelButton.disabled = false; cancelButton.textContent = 'Cancel export';
  cancelExport = () => {
    controller.abort();
    cancelButton.disabled = true; cancelButton.textContent = 'Cancelling…';
    element('export-detail').textContent = 'Cancelling after the current encoding operation';
  };
  exporting = true; setBusy(true); element('export-progress').hidden = false;
  element<HTMLProgressElement>('export-meter').value = 0;
  element('export-percent').textContent = '0%';
  element('export-detail').textContent = 'Preparing video encoder · original audio preserved';
  element('original-badge').hidden = true;
  element('project-status').textContent = 'EXPORTING';
  try {
    renderer.previewFrame();
    const result = await exportProjectVideo({ project, state, canvas, renderer, occlusion, signal: controller.signal,
      onProgress: (completed, total) => {
        if (controller.signal.aborted) return;
        element<HTMLProgressElement>('export-meter').value = completed / total;
        element('export-percent').textContent = `${Math.round(completed / total * 100)}%`;
        element('export-detail').textContent = completed === total ? 'Finishing video and original audio' : `Rendering frame ${completed} / ${total} · original audio preserved`;
      },
    });
    download(result.bytes as BlobPart, `${fileName()}-design.${result.extension}`, result.mime);
    notice(`Video exported: ${result.frames} frames with original source audio when present.`);
  } catch (error) {
    if (!controller.signal.aborted) throw error;
    notice('Export cancelled. Your design remains in the editor.');
  } finally {
    exporting = false; cancelExport = undefined; element('export-progress').hidden = true;
    cancelButton.disabled = false; cancelButton.textContent = 'Cancel export';
    element('original-badge').hidden = !original;
    setBusy(false); element('project-status').textContent = project.motion?.keyframes.length ? 'MOTION CORRECTED' : 'SURFACE READY';
    dirty = true; renderCurrentFrame();
  }
}

const projectInput = element<HTMLInputElement>('project-file');
const artworkInput = element<HTMLInputElement>('artwork-file');
for (const id of ['open-project', 'empty-open']) element(id).addEventListener('click', () => projectInput.click());
projectInput.addEventListener('change', () => { const file = projectInput.files?.[0]; if (file) void importProject(file).catch(report); projectInput.value = ''; });
artworkInput.addEventListener('change', () => { const file = artworkInput.files?.[0]; if (file) void importArtwork(file).catch(report); artworkInput.value = ''; artworkTarget = undefined; });
artworkInput.addEventListener('cancel', () => { artworkTarget = undefined; });
element('choose-artwork').addEventListener('click', () => { artworkTarget = selectedLayer()?.id; artworkInput.click(); });
element('text-tab').addEventListener('click', () => {
  if (state.layers.length >= 32) { notice('A design supports up to 32 layers. Delete a layer before adding more text.', true); return; }
  const layer = initialLayer(crypto.randomUUID()); layer.text = 'YOUR TEXT';
  state.layers.push(layer); state.selectedLayer = layer.id; motion?.setActive(false); syncControls(); renderArtwork();
});
element('image-tab').addEventListener('click', () => { artworkTarget = undefined; artworkInput.click(); });
element('design-text').addEventListener('input', event => { const layer = selectedLayer(); if (layer) { layer.text = (event.target as HTMLTextAreaElement).value; refreshLayers(); renderArtwork(); } });
element('font').addEventListener('change', event => { const layer = selectedLayer(); if (layer) { layer.font = (event.target as HTMLSelectElement).value as DesignLayer['font']; renderArtwork(); } });
element('blend').addEventListener('change', event => { state.blend = (event.target as HTMLSelectElement).value as typeof state.blend; renderArtwork(); });
element('ink').addEventListener('input', event => { const layer = selectedLayer(); if (layer) { layer.color = (event.target as HTMLInputElement).value; renderArtwork(); } });
element('background').addEventListener('change', event => { const layer = selectedLayer(); if (layer) { layer.background = (event.target as HTMLSelectElement).value; renderArtwork(); } });
for (const name of ['opacity', 'scale', 'rotation'] as const) element(name).addEventListener('input', event => { const layer = selectedLayer(); if (layer) { layer[name] = Number((event.target as HTMLInputElement).value); renderArtwork(); } });
element('confidence').addEventListener('input', event => { state.confidence = Number((event.target as HTMLInputElement).value); renderArtwork(); });
for (const [id, name] of [['position-x', 'x'], ['position-y', 'y']] as const) element(id).addEventListener('input', event => { const layer = selectedLayer(), input = event.target as HTMLInputElement; if (layer && input.value !== '' && input.validity.valid) { layer[name] = input.valueAsNumber / 100; renderArtwork(); } });
element('reset-transform').addEventListener('click', () => { const layer = selectedLayer(); if (layer) { Object.assign(layer, { scale: .8, x: .5, y: .5, rotation: 0 }); syncControls(); renderArtwork(); } });
element('play').addEventListener('click', () => void togglePlayback().catch(report));
function bindVideoEvents(media: HTMLVideoElement) {
  media.addEventListener('play', playbackUi); media.addEventListener('pause', playbackUi); media.addEventListener('seeked', () => { dirty = true; });
  const onFrame: VideoFrameRequestCallback = (_now, metadata) => {
    if (media !== video) return;
    presentedTime = metadata.mediaTime; renderCurrentFrame();
    media.requestVideoFrameCallback(onFrame);
  };
  media.requestVideoFrameCallback(onFrame);
}
bindVideoEvents(video);
soundButton.addEventListener('click', () => {
  previewMuted = !previewMuted;
  video.muted = previewMuted;
  soundButton.textContent = previewMuted ? 'Sound off' : 'Sound on';
  soundButton.classList.toggle('active', !previewMuted);
});
seek.addEventListener('input', () => { const time = Math.min(Number(seek.value), video.duration - .001); motion?.cancelDrag(); video.pause(); void seekTo(video, time).catch(report); });
element('loop').addEventListener('click', () => { video.loop = !video.loop; element('loop').classList.toggle('active', video.loop); });
element('show-grid').addEventListener('click', () => { grid = !grid; element('show-grid').classList.toggle('active', grid); dirty = true; });
element('compare').addEventListener('click', () => { original = !original; element('compare').classList.toggle('active', original); element('original-badge').hidden = !original; dirty = true; });
element('save-project').addEventListener('click', () => { if (!project) return; download(saveProject(project, state, artworkBytes) as BlobPart, `${fileName()}.clingframe.zip`, 'application/zip'); notice('Project saved with its source video, tracking and editable design.'); });
element('export-video').addEventListener('click', () => void exportVideo().catch(report));
element('cancel-export').addEventListener('click', () => cancelExport?.());
element('dismiss-notice').addEventListener('click', () => { element('notice').hidden = true; });
document.addEventListener('keydown', event => { if (event.code === 'Space' && event.target instanceof HTMLElement && !['INPUT', 'TEXTAREA', 'SELECT', 'BUTTON'].includes(event.target.tagName)) { event.preventDefault(); void togglePlayback().catch(report); } });
const dropZone = element('drop-zone');
dropZone.addEventListener('dragover', event => { event.preventDefault(); if (!busy) dropZone.classList.add('dragging'); });
dropZone.addEventListener('dragleave', () => dropZone.classList.remove('dragging'));
dropZone.addEventListener('drop', event => { event.preventDefault(); dropZone.classList.remove('dragging'); const file = event.dataTransfer?.files[0]; if (file && !busy) { if (/\.(zip|clingframe)$/i.test(file.name)) void importProject(file).catch(report); else if (project && /^image\/(png|jpeg|webp)$/.test(file.type)) { artworkTarget = undefined; void importArtwork(file).catch(report); } else notice('Drop a Clingframe ZIP, or open a project before adding artwork.', true); } });
canvas.addEventListener('webglcontextlost', event => { event.preventDefault(); video.pause(); cancelExport?.(); notice('The graphics context was lost. Save your project and reload the editor.', true); });
const openAuthor = mountAuthor(importProject, () => { if (busy) return false; video.pause(); return true; });
for (const [id, destination, className] of [['create-surface', 'open-project', 'quiet-button'], ['empty-create', 'empty-open', 'primary-button']] as const) {
  const button = document.createElement('button'); button.id = id; button.className = className;
  button.textContent = id === 'empty-create' ? 'Create from video' : 'Create surface';
  button.addEventListener('click', () => void openAuthor().catch(report));
  element(destination).before(button);
}
const sampleOptions = document.createElement('div');
sampleOptions.className = 'sample-options';
element('empty-create').before(sampleOptions);
for (const [id, name, label] of [['try-garment', 'garment', 'Try garment marker'], ['try-surface', 'cloth', 'Try cloth surface'], ['try-paper-surface', 'paper', 'Try paper surface']] as const) {
  const button = document.createElement('button');
  button.id = id; button.className = 'sample-button'; button.setAttribute('aria-label', label);
  const title = document.createElement('strong'); title.textContent = label;
  const detail = document.createElement('small'); detail.textContent = name === 'garment' ? 'PANEL LABEL · CC BY 3.0' : 'TECHNICAL FOOTAGE';
  button.append(title, detail); sampleOptions.append(button);
  button.addEventListener('click', () => {
    void (async () => {
      if (busy) return;
      setBusy(true, `Opening the real ${name} sample`);
      let file: File;
      try {
        const response = await fetch(exampleUrl(name));
        if (!response.ok) throw new Error(`The example project could not load (${response.status}). Check that the public examples folder is included in this installation.`);
        file = new File([await response.blob()], `${name}.clingframe`, { type: 'application/zip' });
      } finally { setBusy(false); }
      await importProject(file);
    })().catch(report);
  });
}
const sampleDetails = document.createElement('details');
sampleDetails.className = 'sample-details';
sampleDetails.innerHTML = '<summary>About the real samples</summary><p>The garment example places a small panel label on a real clothing clip. Hand occlusion can hide part of the marker. Its CC BY 3.0 source credit remains in the project and exported video. DOT CC0 cloth and paper footage demonstrates editable technical surfaces. All examples were prepared with TAPNext++ and SAM2.1; local tracking drift can remain.</p>';
element('empty-state').append(sampleDetails);
if (distribution.assets) {
  document.querySelector<HTMLAnchorElement>('.brand')!.href = location.href.split('#')[0];
  const sampleArtwork = document.createElement('button');
  sampleArtwork.id = 'sample-artwork'; sampleArtwork.className = 'quiet-button sample-artwork';
  sampleArtwork.textContent = 'Add sample artwork'; sampleArtwork.disabled = true;
  element('image-tab').after(sampleArtwork);
  sampleArtwork.addEventListener('click', () => {
    void (async () => {
      if (busy || !project) return;
      const response = await fetch(exampleUrl('design'));
      if (!response.ok) throw new Error('The bundled artwork could not be opened.');
      artworkTarget = undefined;
      await importArtwork(new File([await response.blob()], 'design.png', { type: 'image/png' }));
    })().catch(report);
  });
}
if (distribution.notices) {
  const licenseButton = document.createElement('button');
  licenseButton.className = 'text-button'; licenseButton.textContent = 'Licenses';
  document.querySelector('.stage-footer')!.append(licenseButton);
  const dialog = document.createElement('dialog'); dialog.id = 'license-dialog'; dialog.className = 'license-dialog'; dialog.setAttribute('aria-labelledby', 'license-heading');
  const heading = document.createElement('h2'); heading.id = 'license-heading'; heading.textContent = 'Source and licenses';
  const content = document.createElement('pre'); content.textContent = distribution.notices;
  const close = document.createElement('button'); close.className = 'quiet-button'; close.textContent = 'Close licenses';
  const save = document.createElement('button'); save.className = 'quiet-button'; save.textContent = 'Save license notices';
  const actions = document.createElement('div'); actions.append(save, close);
  dialog.append(heading, actions, content); document.body.append(dialog);
  licenseButton.addEventListener('click', () => dialog.showModal());
  close.addEventListener('click', () => dialog.close());
  save.addEventListener('click', () => download(distribution.notices!, 'Clingframe-licenses.txt', 'text/plain;charset=utf-8'));
}
element('empty-create').className = 'quiet-button';
element('empty-open').className = 'quiet-button';
document.querySelector('#empty-state > p')!.textContent = 'Put your words on a moving surface. Try the real sample, or create a surface from your own footage.';
motion = mountMotion({
  canvas,
  getProject: () => project,
  getFrame: () => project ? frameAt(presentedTime, project.manifest) : 0,
  pause: () => video.pause(),
  seek: async frame => { if (project) await seekTo(video, Math.min((frame + .5) / project.manifest.fps, video.duration - .000001)); },
  commit: next => { project = next; renderer.setProject(next); element('project-status').textContent = next.motion?.keyframes.length ? 'MOTION CORRECTED' : 'SURFACE READY'; dirty = true; renderCurrentFrame(); },
  preview: (frame, positions) => { renderer.previewFrame(frame, positions); dirty = true; renderCurrentFrame(); },
  active: value => { if (value) { original = false; element('compare').classList.remove('active'); element('original-badge').hidden = true; } dirty = true; renderCurrentFrame(); },
});
requestAnimationFrame(draw);
