type Point = [number, number];
type Selection = { corners: Point[]; points: Point[]; labels: number[] };
type UploadedVideo = { id: string; width: number; height: number; fps: number; frame_count: number; source_url: string };
type Job = { state: 'queued' | 'running' | 'complete' | 'failed' | 'cancelled'; progress?: { stage: string; current: number; total: number }; error?: string; project_url?: string };

function isLocalAuthorOrigin() {
  return ['http:', 'https:'].includes(location.protocol) && ['127.0.0.1', 'localhost', '[::1]'].includes(location.hostname);
}

function authorFetch(path: string, options?: RequestInit) {
  if (!isLocalAuthorOrigin()) throw new Error('Surface preparation requires the Clingframe studio running on your own machine.');
  return fetch(localApiPath(path), { ...options, redirect: 'error' });
}

function localApiPath(path: string) {
  if (typeof path !== 'string' || !path.startsWith('/api/')) throw new Error('The author service returned an invalid local resource URL.');
  return path;
}

async function responseJson<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const body = response.headers.get('content-type')?.includes('application/json') ? await response.json() as { detail?: unknown } : { detail: await response.text() };
    const detail = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail);
    throw new Error(`Author service returned ${response.status}: ${(detail || response.statusText).slice(0, 500)}`);
  }
  return response.json() as Promise<T>;
}

export function validCorners(points: Point[]) {
  if (points.length !== 4) return false;
  const cross = points.map((a, i) => {
    const b = points[(i + 1) % 4], c = points[(i + 2) % 4];
    return (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]);
  });
  return cross.every(value => value > 1);
}

export function mountAuthor(onProject: (file: File) => Promise<void>, canOpen: () => boolean) {
  const dialog = document.createElement('dialog');
  dialog.className = 'author-dialog';
  dialog.innerHTML = `
    <header class="author-header"><div><span class="eyebrow">CREATE A SURFACE</span><h2>Give your video a new possibility.</h2></div><button data-id="close" class="icon-button" aria-label="Close surface creator">×</button></header>
    <section class="author-local-guide" data-id="local-guide" hidden><span class="eyebrow">PREPARE ON YOUR MACHINE</span><h3>Your footage stays local.</h3><p>Install Clingframe and its tracking models using the repository's “Prepare your own video” guide. Start the local studio:</p><pre><code>clingframe studio --checkpoint .cache/models/tapnextpp_ckpt.pt --mask-checkpoint .cache/models/sam2.1_hiera_small.pt</code></pre><p>Open <a href="http://127.0.0.1:8768" target="_blank" rel="noopener">http://127.0.0.1:8768</a> to select footage and prepare a surface. This hosted editor opens existing templates and exports designs directly in your browser.</p></section>
    <div class="author-layout">
      <section class="author-preview-panel"><div class="author-preview" data-id="preview"><canvas data-id="canvas" hidden aria-label="Reference video frame: select four surface corners and foreground mask points"></canvas><div data-id="empty"><span class="eyebrow">START WITH REAL FOOTAGE</span><h3>A surface worth<br>making your own.</h3><p>Upload a short video of a shirt, sign, page,<br>or another visible surface.</p><button data-id="choose-empty" class="primary-button">Choose a video</button></div></div><div class="author-frame"><label>Reference frame<input data-id="frame-number" type="number" min="0" max="0" value="0" disabled></label><input data-id="frame" type="range" min="0" max="0" value="0" step="1" disabled aria-label="Reference frame"><span data-id="frame-total">NO VIDEO</span></div><p class="field-note">Choose a clear view of the surface. Changing the reference frame clears the selection.</p></section>
      <section class="author-inspector"><div class="section-heading"><span>01 / FOOTAGE</span><span data-id="video-size">LOCAL VIDEO</span></div><button data-id="choose" class="quiet-button">Choose video</button><p data-id="video-name" class="field-note">MP4 or WebM that plays in your browser.</p><fieldset data-id="controls" disabled>
        <div class="section-heading"><span>02 / SURFACE</span><button data-id="clear" class="text-button" type="button">Clear selection</button></div><label class="select-label">Project name<input data-id="name" type="text" maxlength="120" value="My surface"></label><div class="author-tools"><button data-id="surface" class="pill-button active" type="button">Four corners</button><button data-id="positive" class="pill-button" type="button">+ Mask point</button><button data-id="negative" class="pill-button" type="button">− Mask point</button></div><p data-id="instruction" class="field-note">Click top-left, top-right, bottom-right, bottom-left, then drag a corner to adjust it.</p><div class="author-selection-count"><span data-id="selection-count">0 / 4 corners</span><button data-id="undo" class="text-button" type="button">Undo point</button></div><label class="select-label">Surface grid<select data-id="grid"><option value="7" selected>7 × 7 points</option><option value="9">9 × 9 points</option><option value="15">15 × 15 points</option><option value="21">21 × 21 points</option><option value="25">25 × 25 points</option></select></label>
        <div class="section-heading"><span>03 / OCCLUSION</span></div><label class="select-label">Mask identifies<select data-id="mask-mode"><option value="foreground">Foreground in front of the design</option><option value="surface">The surface receiving the design</option></select></label><p class="field-note">Place positive points inside that object and negative points outside it. With no mask points, the design can cover foreground objects.</p>
      </fieldset><div class="author-model-state" data-id="models">Checking the local author service…</div><button data-id="prepare" class="primary-button author-prepare" disabled>Create surface project <span>→</span></button><div class="author-job" data-id="job" hidden><strong data-id="job-stage">Preparing</strong><progress data-id="job-progress" max="1" value="0"></progress><span data-id="job-detail"></span></div><p class="author-error" data-id="error" role="alert" hidden></p></section>
    </div><input data-id="file" type="file" accept="video/mp4,video/webm,.mp4,.webm" hidden>`;
  document.body.append(dialog);
  const el = <T extends HTMLElement = HTMLElement>(id: string) => {
    const found = dialog.querySelector<T>(`[data-id="${id}"]`);
    if (!found) throw new Error(`Missing author interface element: ${id}`);
    return found;
  };
  const canvas = el<HTMLCanvasElement>('canvas');
  const context = canvas.getContext('2d');
  if (!context) throw new Error('The browser could not create the surface selection canvas.');
  const video = document.createElement('video');
  video.muted = true; video.playsInline = true; video.preload = 'auto';
  let uploaded: UploadedVideo | undefined;
  let selection: Selection = { corners: [], points: [], labels: [] };
  let history: Selection[] = [];
  let mode: 'surface' | 'positive' | 'negative' = 'surface';
  let ready = false, busy = false, seeking = false;
  let maskReady = false;
  let activeJob: string | undefined;
  let frame = 0, seekRevision = 0;
  let dragging = -1;
  const cancelButton = document.createElement('button');
  cancelButton.className = 'text-button'; cancelButton.textContent = 'Cancel preparation'; cancelButton.hidden = true;
  el('job').append(cancelButton);
  const resumeButton = document.createElement('button');
  resumeButton.className = 'text-button'; resumeButton.textContent = 'Check preparation status'; resumeButton.hidden = true;
  el('job').append(resumeButton);
  const limits = document.createElement('p');
  limits.className = 'field-note'; limits.textContent = 'Constant frame rate · up to 30 seconds · 512 MB upload · 2 GB decoded video';
  el('video-name').after(limits);

  function showError(error: unknown) {
    el('error').textContent = error instanceof Error ? error.message : String(error);
    el('error').hidden = false;
  }

  function update() {
    el<HTMLFieldSetElement>('controls').disabled = busy || !!activeJob || !uploaded || seeking || !ready;
    for (const id of ['choose', 'choose-empty', 'file']) el<HTMLInputElement>(id).disabled = busy || !ready || !isLocalAuthorOrigin();
    el<HTMLButtonElement>('close').disabled = busy;
    if (activeJob) for (const id of ['choose', 'choose-empty']) el<HTMLButtonElement>(id).disabled = true;
    for (const id of ['frame', 'frame-number']) el<HTMLInputElement>(id).disabled = busy || !!activeJob || !uploaded;
    el<HTMLButtonElement>('prepare').disabled = busy || !!activeJob || seeking || !ready || !uploaded || !validCorners(selection.corners) || (selection.points.length > 0 && (!selection.labels.includes(1) || !maskReady));
    for (const id of ['positive', 'negative']) el<HTMLButtonElement>(id).disabled = !maskReady;
    el<HTMLSelectElement>('mask-mode').disabled = !maskReady;
    el('selection-count').textContent = selection.corners.length === 4 && !validCorners(selection.corners) ? 'Use clockwise corners: top-left → top-right → bottom-right → bottom-left' : `${selection.corners.length} / 4 corners · ${selection.points.length} mask points`;
    el<HTMLButtonElement>('undo').disabled = history.length === 0 || busy;
  }

  function draw() {
    if (!uploaded || video.readyState < 2) return;
    const ctx = context!;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.drawImage(video, 0, 0);
    const unit = canvas.width / Math.max(1, canvas.clientWidth);
    if (selection.corners.length) {
      ctx.beginPath(); selection.corners.forEach(([x, y], i) => i ? ctx.lineTo(x, y) : ctx.moveTo(x, y));
      if (selection.corners.length === 4) { ctx.closePath(); ctx.fillStyle = 'rgba(247,170,73,.14)'; ctx.fill(); }
      ctx.strokeStyle = '#f7aa49'; ctx.lineWidth = 2 * unit; ctx.stroke();
      selection.corners.forEach(([x, y], i) => {
        ctx.beginPath(); ctx.arc(x, y, 9 * unit, 0, Math.PI * 2); ctx.fillStyle = '#f7aa49'; ctx.fill();
        ctx.fillStyle = '#171815'; ctx.font = `bold ${11 * unit}px Arial`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(String(i + 1), x, y);
      });
    }
    selection.points.forEach(([x, y], i) => {
      ctx.beginPath(); ctx.arc(x, y, 7 * unit, 0, Math.PI * 2); ctx.fillStyle = selection.labels[i] ? '#7bd6a2' : '#f37f79'; ctx.fill();
      ctx.strokeStyle = '#171815'; ctx.lineWidth = 2 * unit; ctx.beginPath(); ctx.moveTo(x - 3 * unit, y); ctx.lineTo(x + 3 * unit, y);
      if (selection.labels[i]) { ctx.moveTo(x, y - 3 * unit); ctx.lineTo(x, y + 3 * unit); }
      ctx.stroke();
    });
  }

  const remember = () => { history.push(structuredClone(selection)); };
  const resetSelection = () => { selection = { corners: [], points: [], labels: [] }; history = []; update(); draw(); };
  const position = (event: PointerEvent): Point => {
    const rect = canvas.getBoundingClientRect();
    return [Math.max(0, Math.min(canvas.width - 1, (event.clientX - rect.left) * canvas.width / rect.width)), Math.max(0, Math.min(canvas.height - 1, (event.clientY - rect.top) * canvas.height / rect.height))];
  };
  canvas.addEventListener('pointerdown', event => {
    if (busy || activeJob || seeking || !uploaded) return;
    const point = position(event);
    if (mode === 'surface') {
      const radius = 16 * canvas.width / canvas.clientWidth;
      dragging = selection.corners.findIndex(([x, y]) => Math.hypot(x - point[0], y - point[1]) <= radius);
      if (dragging >= 0) { remember(); canvas.setPointerCapture(event.pointerId); }
      else if (selection.corners.length < 4) { remember(); selection.corners.push(point); }
    } else { remember(); selection.points.push(point); selection.labels.push(mode === 'positive' ? 1 : 0); }
    update(); draw();
  });
  canvas.addEventListener('pointermove', event => { if (dragging >= 0 && !busy && !activeJob) { selection.corners[dragging] = position(event); update(); draw(); } });
  canvas.addEventListener('pointerup', () => { dragging = -1; });
  canvas.addEventListener('pointercancel', () => { dragging = -1; });

  async function upload(file: File) {
    requireReady();
    if (file.size > 512 * 1024 * 1024) throw new Error('Choose a video smaller than 512 MB.');
    uploaded = undefined; canvas.hidden = true; el('empty').hidden = false; resetSelection();
    busy = true; update(); el('error').hidden = true;
    el('video-name').textContent = `Uploading ${file.name} to your local author service…`;
    try {
      const form = new FormData(); form.append('video', file);
      const result = await responseJson<UploadedVideo>(await authorFetch('/api/videos', { method: 'POST', headers: { 'X-Clingframe-Client': 'studio' }, body: form }));
      if (!result.id || ![result.width, result.height, result.fps, result.frame_count].every(value => Number.isFinite(value) && value > 0)) throw new Error('The author service returned invalid video metadata.');
      const url = localApiPath(result.source_url);
      await new Promise<void>((resolve, reject) => {
        const cleanup = () => { clearTimeout(timer); video.removeEventListener('loadeddata', done); video.removeEventListener('error', failed); };
        const done = () => { cleanup(); resolve(); };
        const failed = () => { cleanup(); reject(new Error('This video could not play in the browser. Upload an H.264 MP4 or compatible WebM.')); };
        const timer = setTimeout(() => { cleanup(); reject(new Error('The local video did not load within 30 seconds.')); }, 30000);
        video.addEventListener('loadeddata', done, { once: true }); video.addEventListener('error', failed, { once: true });
        video.src = url; video.load();
      });
      if (video.videoWidth !== result.width || video.videoHeight !== result.height) throw new Error('The browser and author service disagree on the video dimensions.');
      uploaded = result; frame = 0; canvas.width = result.width; canvas.height = result.height;
      canvas.hidden = false; el('empty').hidden = true;
      el('video-name').textContent = file.name;
      el('video-size').textContent = `${result.width} × ${result.height}`;
      el('frame-total').textContent = `/ ${result.frame_count - 1}`;
      el<HTMLInputElement>('name').value = file.name.replace(/\.[^.]+$/, '').slice(0, 120);
      for (const id of ['frame', 'frame-number']) { el<HTMLInputElement>(id).max = String(result.frame_count - 1); el<HTMLInputElement>(id).value = '0'; }
      resetSelection();
    } finally { if (!uploaded) el('video-name').textContent = 'Choose an MP4 or WebM video that plays in your browser.'; busy = false; update(); }
  }

  async function selectFrame(next: number) {
    if (!uploaded || busy || !Number.isInteger(next) || next < 0 || next >= uploaded.frame_count) return;
    const revision = ++seekRevision;
    seeking = true; update();
    for (const id of ['frame', 'frame-number']) el<HTMLInputElement>(id).value = String(next);
    try {
      await new Promise<void>((resolve, reject) => {
        const done = () => { clearTimeout(timer); resolve(); };
        const timer = setTimeout(() => { video.removeEventListener('seeked', done); reject(new Error('The selected reference frame could not decode.')); }, 15000);
        video.addEventListener('seeked', done, { once: true });
        video.currentTime = Math.min((next + .5) / uploaded!.fps, video.duration - .000001);
      });
      if (revision === seekRevision) { frame = next; resetSelection(); }
    } finally { if (revision === seekRevision) { seeking = false; update(); } }
  }

  async function prepare(resumeId?: string) {
    requireReady();
    if (busy || (!resumeId && (!uploaded || !ready || !validCorners(selection.corners) || seeking || activeJob))) return;
    busy = true; update(); el('error').hidden = true; el('job').hidden = false;
    resumeButton.hidden = true;
    el('job-stage').textContent = resumeId ? 'Checking preparation status' : 'Starting surface preparation';
    try {
      if (!resumeId) {
        const body: Record<string, unknown> = { surface: { name: el<HTMLInputElement>('name').value || 'My surface', reference_frame: frame, corners: selection.corners, grid_size: Number(el<HTMLSelectElement>('grid').value) } };
        if (selection.points.length) body.mask = { points: selection.points, labels: selection.labels, mode: el<HTMLSelectElement>('mask-mode').value };
        const started = await responseJson<{ job_id: string }>(await authorFetch(`/api/videos/${encodeURIComponent(uploaded!.id)}/prepare`, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Clingframe-Client': 'studio' }, body: JSON.stringify(body) }));
        if (!started.job_id) throw new Error('The author service did not return a job identifier.');
        activeJob = started.job_id;
      }
      const jobId = activeJob!; cancelButton.hidden = false; cancelButton.disabled = false;
      for (;;) {
        const job = await responseJson<Job>(await authorFetch(`/api/jobs/${encodeURIComponent(jobId)}`));
        if (job.state === 'failed') { activeJob = undefined; throw new Error(job.error || 'Surface preparation failed. Check the local author service output.'); }
        if (job.state === 'cancelled') { activeJob = undefined; el('job-stage').textContent = 'Preparation cancelled'; el('job-detail').textContent = 'Your selection is ready to edit.'; break; }
        if (job.state === 'complete') {
          if (!job.project_url) throw new Error('The completed job has no surface project download.');
          el('job-stage').textContent = 'Opening your surface project';
          const response = await authorFetch(job.project_url);
          if (!response.ok) throw new Error(`The completed project could not download (${response.status}).`);
          await onProject(new File([await response.blob()], `${el<HTMLInputElement>('name').value || 'surface'}.clingframe`, { type: 'application/zip' }));
          activeJob = undefined; dialog.close(); break;
        }
        if (!['queued', 'running'].includes(job.state)) throw new Error('The author service returned an unknown preparation state.');
        el('job-stage').textContent = job.progress?.stage || (job.state === 'queued' ? 'Waiting for the local processor' : 'Preparing surface');
        const current = job.progress?.current || 0, total = job.progress?.total || 0;
        const progress = el<HTMLProgressElement>('job-progress');
        if (total > 0) progress.value = current / total; else progress.removeAttribute('value');
        el('job-detail').textContent = total > 0 ? `${current} / ${total}` : 'Processing locally. Keep this page open.';
        await new Promise(resolve => setTimeout(resolve, 1000));
      }
    } finally { busy = false; cancelButton.hidden = !activeJob; resumeButton.hidden = !activeJob; update(); }
  }
  resumeButton.addEventListener('click', () => { if (activeJob) void prepare(activeJob).catch(showError); });

  cancelButton.addEventListener('click', () => {
    if (!activeJob) return;
    requireReady();
    cancelButton.disabled = true;
    void authorFetch(`/api/jobs/${encodeURIComponent(activeJob)}/cancel`, { method: 'POST', headers: { 'X-Clingframe-Client': 'studio' } }).then(responseJson).then(() => {
      if (!busy) { activeJob = undefined; cancelButton.hidden = true; resumeButton.hidden = true; el('job-stage').textContent = 'Preparation cancelled'; update(); }
    }).catch(error => { cancelButton.disabled = false; showError(error); });
  });

  const input = el<HTMLInputElement>('file');
  function requireReady() {
    if (!isLocalAuthorOrigin() || !ready) throw new Error('Start the local Clingframe studio and finish model setup before choosing or preparing footage.');
  }
  for (const id of ['choose', 'choose-empty']) el(id).addEventListener('click', () => { requireReady(); input.click(); });
  input.addEventListener('change', () => { const file = input.files?.[0]; if (file) void upload(file).catch(showError); input.value = ''; });
  for (const id of ['frame', 'frame-number']) el(id).addEventListener('input', event => { const input = event.target as HTMLInputElement; if (input.validity.valid && input.value) void selectFrame(input.valueAsNumber).catch(showError); });
  for (const next of ['surface', 'positive', 'negative'] as const) el(next).addEventListener('click', () => {
    mode = next;
    for (const id of ['surface', 'positive', 'negative']) el(id).classList.toggle('active', id === next);
    el('instruction').textContent = next === 'surface' ? 'Click top-left, top-right, bottom-right, then bottom-left. Drag a corner to adjust it.' : next === 'positive' ? 'Click inside the object selected under “Mask identifies”. Positive points keep that object in the mask.' : 'Click outside the object to exclude those regions from its mask.';
  });
  el('undo').addEventListener('click', () => { if (history.length) selection = history.pop()!; update(); draw(); });
  el('clear').addEventListener('click', resetSelection);
  el('prepare').addEventListener('click', () => void prepare().catch(showError));
  el('close').addEventListener('click', () => dialog.close());
  dialog.addEventListener('cancel', event => { if (busy) event.preventDefault(); });
  window.addEventListener('resize', draw);

  return async () => {
    if (!canOpen()) return;
    dialog.showModal(); draw(); el('error').hidden = true;
    el('models').textContent = 'Checking the local author service…';
    ready = false; maskReady = false; update();
    const local = isLocalAuthorOrigin();
    el('local-guide').hidden = local;
    dialog.querySelector<HTMLElement>('.author-layout')!.hidden = !local;
    if (!local) return;
    try {
      const health = await responseJson<{ models_ready: boolean; mask_ready: boolean }>(await authorFetch('/api/health'));
      ready = health.models_ready === true;
      maskReady = health.mask_ready === true;
      el('models').textContent = ready ? maskReady ? 'Tracking and mask models are ready. Preparation runs on your machine.' : 'Tracking is ready. Install the mask model to use foreground points.' : 'Local models are not ready. Complete the author service model setup before preparing a surface.';
    } catch (error) {
      el('models').textContent = 'Start the local Clingframe author service to prepare surfaces.';
      showError(error);
    } finally { update(); }
  };
}
