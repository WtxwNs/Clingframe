# Clingframe local studio

Open a compiled Clingframe surface project, replace its design, and export a video with the artwork following the tracked surface. Design changes reuse the project's existing tracking data.

## Run

Requires Node.js 20.19+ or 22.12+ and a current desktop browser with WebGL 2, `requestVideoFrameCallback`, Web Audio, and MediaRecorder.

```sh
cd web
npm ci
npm run dev
```

Open `http://127.0.0.1:5173`. **Try a real surface** opens the included prepared cloth sample with no GPU or model download. Use **Create surface** to prepare your own footage through the local author service on port 8768, or **Open project** to select a compiled `.zip` or `.clingframe` file.

The included sample uses DOT CC0 deforming-cloth footage: 64 frames shown at 12 fps, prepared by TAPNext++ and SAM2.1. It is a technical editing sample, with local tracking drift as the cloth deforms. It does not demonstrate a finished clothing advertisement. Input attribution and preparation details are in the repository's `docs/inputs.md`.

## Prepare a video

Start the local author service and install its tracking models using the repository instructions. The Vite server proxies `/api` to `http://127.0.0.1:8768`.

Choose **Create surface**, upload your video, and select a clear reference frame. Click the surface's top-left, top-right, bottom-right, and bottom-left corners; drag any corner to adjust it. Optional positive and negative mask points identify a foreground object or the target surface. With no mask points, the artwork can cover objects in front of the surface.

Choose **Create surface project** to run preparation. The selection stays fixed during processing. The progress panel supports cancellation; completed projects open directly in the editor. Uploads stay on the local machine. The server accepts constant-frame-rate clips up to 30 seconds and 512 MB, with a 2 GB decoded-video limit. Variable-frame-rate video is rejected; convert it to constant frame rate before uploading.

## Create and export

1. Open a compiled project containing `manifest.json`, `surface.json`, and its source video.
2. Use **Add text** and **Add artwork** to combine text with PNG, JPEG, or WebP images. Transparent PNGs preserve the surface around the design. The included `public/examples/design.png` is an original Clingframe graphic distributed under the project license.
3. Select a layer to adjust its placement, scale, rotation, and opacity. Layer controls hide, reorder, or delete individual layers. The top layer in the list appears in front. Blend mode and tracking confidence apply to the entire surface. **Original** shows the source; the mesh button displays the tracked triangles. **Sound on** plays the source audio.
4. Use **Save project** to download an editable ZIP with the source, tracking, ordered design layers, and images. Reopen that ZIP to continue editing.
5. Use **Export video** to record the composition at the source resolution with its source audio. The browser chooses a supported WebM or MP4 encoder. Export runs in real time; keep the tab visible. Switching tabs cancels recording.

## Correct local motion drift

Choose **Correct motion**, pause on a frame, and drag a tracked vertex onto its real position in the footage. Releasing the point adds a correction keyframe. Nearby points move smoothly, and corrections interpolate over time. The reference frame remains fixed; choose another frame to add a correction. Up to 32 distinct control points can be corrected across the clip.

Use the frame buttons or correction-frame chips to navigate. **Undo**, **Redo**, **Remove point keyframe**, and **Clear all corrections** retain access to the original tracking. A correction that folds or degenerates any triangle is rejected with its frame and triangle number. This editing step runs in the browser without model inference.

Saved projects put the corrected result in the standard `surface.json` path declared by the manifest. `surface.original.json` and `motion.json` preserve the original tracking and correction keyframes for later editing. Reopening verifies that the standard surface and correction data agree, so corrections are applied once. Clearing all corrections restores the original tracking file.

Editing and export happen locally in the browser. Import accepts ZIPs up to 512 MB compressed and 768 MB unpacked. A design supports up to 32 layers; image imports are limited to 50 MB and 8192 pixels per side, with 64 megapixels across decoded images. Foreground masks decode during import with progress feedback, then use the same frame index as the tracked surface. The mask cache accepts up to 16 megapixels per frame and 256 MB of compressed mask data. Browser memory and texture limits also apply. Video export depends on the browser encoder and playback performance; it is not an offline frame-by-frame encoder.

## Project format

`manifest.json` version 1 declares `width`, `height`, `fps`, `frame_count`, `reference_frame`, `source`, and `surface`. Optional fields include `name`, `surface_aspect_ratio`, and `occlusion`.

`surface.json` contains:

- `vertices[frame][vertex]`: pixel `[x, y]` positions.
- `uv[vertex]`: normalized `[u, v]` texture positions.
- `triangles[triangle]`: three vertex indices.
- `confidence[frame][vertex]`: values from zero to one.

Optional `occlusion` video has the same dimensions and duration as the source. White preserves foreground pixels; black permits the artwork. Intermediate values soften the boundary.

Saved ZIPs preserve source and tracking files. `editor.json` version 2 stores an ordered `layers` array, the selected layer, and surface-wide blend/confidence settings. Each layer stores its own transform, opacity, visibility, text settings, and optional image path. Image files are stored under `assets/`; single-layer version 1 projects with `asset.png` remain readable. Text and image design settings remain editable.

## Check

```sh
npm run build
npm test
```

The default tests validate mesh mathematics, frame-indexed mask access, corner ordering, boundary conditions, and malformed project handling. They use the included real cloth project and PNG to check editable ZIP saves, motion corrections, and independent text/image layers. Set `CLINGFRAME_TEST_PROJECT` or `CLINGFRAME_TEST_PNG` to check another actual project or image.

`scripts/check-media.py` uses the Python project's PyAV dependency to decode a real project's source and mask videos, verify their frame counts and timestamps, and write numerical mask data for the TypeScript cache check:

```sh
python scripts/check-media.py public/examples/cloth.clingframe .cache/mask-contract
```

Set `CLINGFRAME_TEST_MASKS` to that output directory to include the actual-mask cache check; this check is explicitly skipped when the directory is not supplied. These file and numerical checks do not verify browser rendering, playback, or audio recording.
