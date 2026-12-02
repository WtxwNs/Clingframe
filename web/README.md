# Clingframe local studio

Open a compiled Clingframe surface project, replace its design, and export a video with the artwork following the tracked surface. Design changes reuse the project's existing tracking data.

## Open the standalone studio

The [online editor](https://wtxwns.github.io/Clingframe/) opens prepared templates
over HTTPS. Your selected projects and artwork stay in the browser. The actual
hosted garment workflow has completed editing, saving/reopening and full export.
For publishing a static build, see [hosting.md](../docs/hosting.md).

Download `Clingframe.html` from the GitHub release and open it in a current desktop Chrome or Edge. The single file contains the application, three real templates, and the original sample artwork. It runs directly from `file://`; Node.js, Python, a web server, and model downloads are unnecessary for editing these templates.

Choose **Try garment marker**, **Try cloth surface** or **Try paper surface**, edit the text, and use **Add sample artwork** or your own image. **Save project** downloads an editable project; **Export video** encodes every source frame. The **Licenses** button opens the complete bundled notices and can save them as a text file. The brand link returns to the same HTML file. Preparing new footage uses the local author studio described below.

**Source credit** displays and downloads a project's included `SOURCE.txt`.
Saved projects preserve it, and exported videos include it in comment metadata.
Keep this credit alongside shared compositions when a destination removes
metadata. The garment example uses CC BY 3.0 Cooper Hewitt footage; its full
source and transformations are recorded in `docs/inputs.md`.

The standalone workflow has been exercised in isolated Chromium with no server, security bypass flags, or HTTP requests. The browser still needs its WebGL 2 and WebCodecs features enabled.

## Run

Requires Node.js 22.12+ and a current desktop browser with WebGL 2, `requestVideoFrameCallback`, and WebCodecs video decoding and encoding.

```sh
cd web
npm ci
npm run dev
```

Open `http://127.0.0.1:5173`. The three **Try** buttons open the included prepared examples with no GPU or model download. Use **Create surface** to prepare your own footage through the local author service on port 8768, or **Open project** to select a compiled `.zip` or `.clingframe` file.

The examples use DOT CC0 cloth and paper footage: 64 frames each, shown at 12 fps and prepared with TAPNext++ and SAM2.1. Both are labelled technical footage. Local tracking drift can remain, and correction tools preserve manual adjustments. Input attribution and preparation details are in the repository's `docs/inputs.md`.

## Prepare a video

Start the local author service and install its tracking models using the repository instructions. The Vite server proxies `/api` to `http://127.0.0.1:8768`.

Video selection and preparation are enabled only on `localhost`, `127.0.0.1`, or `[::1]` after the local service confirms that its models are ready. A hosted editor displays instructions for starting that local studio. It keeps template editing and export available, and sends no source footage to its hosting provider.

Choose **Create surface** and upload your original video. Preview it and set the
start/end times, output size and constant frame rate. **Apply clip** converts only
that interval; the interface shows its exact frame count, duration and dimensions.
Then select a clear reference frame and click the surface's top-left, top-right,
bottom-right and bottom-left corners. The default surface grid has 7 × 7 points.
Optional positive and negative mask points identify a foreground object or the
target surface. With no mask points, the artwork can cover objects in front.

Choose **Create surface project** to run preparation. The selection stays fixed
during processing. The progress panel supports cancellation; completed projects
open directly in the editor. Uploads stay on the local machine and can be up to
512 MB. Original duration and variable frame rate do not impose the clip limits:
the selected output must fit 30 seconds and 2 GiB of decoded RGB. The interface
shows the estimate and rejects excessive settings before conversion. Conversion
uses the requested size and frame rate, including necessary frame duplication
or dropping; it never automatically selects a lower resolution.

Start/end values are relative to the first video frame. Native original-file
preview requires a supported codec and a zero-origin video timeline. The UI
explains unavailable previews and disables playhead selection; numeric selection
uses the source metadata and produces a zero-origin H.264 clip.

## Create and export

1. Open a compiled project containing `manifest.json`, `surface.json`, and its source video.
2. Use **Add text** and **Add artwork** to combine text with PNG, JPEG, or WebP images. Transparent PNGs preserve the surface around the design. The included `public/examples/design.png` is an original Clingframe graphic distributed under the project license.
3. Select a layer to adjust its placement, scale, rotation, and opacity. Layer controls hide, reorder, or delete individual layers. The top layer in the list appears in front. Blend mode and tracking confidence apply to the entire surface. **Original** shows the source; the mesh button displays the tracked triangles. **Sound on** plays the source audio.
4. Use **Save project** to download an editable ZIP with the source, tracking, ordered design layers, and images. Reopen that ZIP to continue editing.
5. Use **Export video** to render every source frame at its original resolution and timestamp. Foreground masks and surface geometry use that frame's index. The original encoded audio is preserved when present. The progress indicator counts completed frames, and **Cancel export** stops processing while retaining the editable project.

## Correct local motion drift

Choose **Correct motion**, pause on a frame, and drag a tracked vertex onto its real position in the footage. Releasing the point adds a correction keyframe. Nearby points move smoothly, and corrections interpolate over time. The reference frame remains fixed; choose another frame to add a correction. Up to 32 distinct control points can be corrected across the clip.

Use the frame buttons or correction-frame chips to navigate. **Undo**, **Redo**, **Remove point keyframe**, and **Clear all corrections** retain access to the original tracking. A correction that folds or degenerates any triangle is rejected with its frame and triangle number. This editing step runs in the browser without model inference.

Saved projects put the corrected result in the standard `surface.json` path declared by the manifest. `surface.original.json` and `motion.json` preserve the original tracking and correction keyframes for later editing. Reopening verifies that the standard surface and correction data agree, so corrections are applied once. Clearing all corrections restores the original tracking file.

Editing and export happen locally in the browser. Import accepts ZIPs up to 512 MB compressed and 768 MB unpacked. A design supports up to 32 layers; image imports are limited to 50 MB and 8192 pixels per side, with 64 megapixels across decoded images. Foreground masks decode during import with progress feedback, then use the same frame index as the tracked surface. The mask cache accepts up to 16 megapixels per frame and 256 MB of compressed mask data. Browser memory and texture limits also apply. Export uses Mediabunny and WebCodecs to decode, composite, and encode every frame with backpressure. Unsupported source audio or video encoders produce an actionable error; save the project to continue on a compatible browser.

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

Set `CLINGFRAME_TEST_MASKS` to that output directory to include the actual-mask cache check; this check is explicitly skipped when the directory is not supplied. Browser rendering and encoded output have separate end-to-end checks below.

The application end-to-end suite uses its own headless Chromium and a dedicated local server on port 5174:

```sh
npm run browser:install
npm run test:e2e
```

The browser, temporary profile, and downloaded artifacts stay under the repository's `.cache` directory. The tests open the actual cloth template, edit text and image layers, save and reopen the downloaded ZIP, drag a real mesh vertex, undo the correction, cancel an export, and export an encoded video through the application's frame-by-frame encoder. DOM geometry and actionability checks cover desktop and narrow layouts. Screenshots, browser recordings, and traces are disabled for this test suite.

Build and check the single-file distribution separately:

```sh
npm run build:standalone
npm run test:standalone
```

The build writes `../.cache/standalone/Clingframe.html`. Vite and `vite-plugin-singlefile` inline the application and embedded examples without changing the normal `dist` build. The test copies only that HTML into an isolated directory, opens it through `file://`, edits both real templates, saves and reopens each downloaded project, exports both videos, and checks the bundled license download. Actual outputs and the network-request record are stored in `../.cache/standalone-downloads`.

Inspect the exported file independently with the Python project's media dependencies:

```sh
python scripts/check-export.py ../.cache/browser-downloads/Cloth-design-DOT-C10-design.mp4 ../.cache/browser-downloads/corrected.clingframe ../.cache/browser-downloads/decoded-video.json --require-design
```

The checker decodes every frame and audio stream, checks dimensions and timing, and compares visible surface regions against the source at separated times. `browser-run.json` records the actual download filename. `CLINGFRAME_AUDIO_PROJECT` optionally supplies a declared audio calibration template for the encoder's audio test; the included cloth sample has no source audio.

Generate the declared mathematical audio calibration over the real cloth footage
from the repository root, with the Python environment active:

```sh
python web/scripts/create-audio-calibration.py web/public/examples/cloth.clingframe .cache/audio-calibration zero-aac
python web/scripts/create-audio-calibration.py web/public/examples/cloth.clingframe .cache/audio-calibration offset-aac
python web/scripts/create-audio-calibration.py web/public/examples/cloth.clingframe .cache/audio-calibration opus
```

The helper preserves and checks every source video's decoded pixel, writes each
mode's project and calibration JSON, and refuses to overwrite existing outputs.
Open a generated project in the editor, add a design, export it, then check the
actual downloaded file with its matching calibration:

```sh
python web/scripts/check-export.py .cache/my-offset-export.mp4 .cache/audio-calibration/offset-aac.clingframe .cache/audio-calibration/offset-aac-export-check.json --calibration .cache/audio-calibration/offset-aac.json --require-design
```

Replace the first path with the actual download. These signals check frequency,
channel separation and timing; speech and music quality are outside this check.

The local-author browser check uses the real DOT cloth video, the checked-in `examples/dot-cloth.surface.json` and mask point, and a running author service with its real models. Set `CLINGFRAME_AUTHOR_VIDEO` to that source video, then run `npm run test:e2e -- author.spec.ts`. It uploads the footage, clicks the four actual corners, prepares a 7 × 7 surface, opens the generated project, and downloads an editable project and rendered video. This check is explicitly skipped when its input is not supplied.

## Record the real demonstration

```sh
npm run demo:record
```

This separate command records actual studio operations at their original speed: open cloth, edit text and artwork, play the composition, save and reopen the downloaded project, export the finished video, and edit the paper surface. It writes `.cache/demo/clingframe-studio.webm` at the repository root, alongside the exported composition, editable project, and an action timeline. Preparation and export waits remain in the recording. No subtitles, simulated API responses, or screenshots are added.
