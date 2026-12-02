# Recorded execution and reproduction

Updated on 2 December 2026. These results describe actual engineering checks
on the specified inputs. Independent user adoption remains unverified.

## Environment

Windows, RTX 5090 Laptop GPU (24,463 MiB VRAM), driver 591.91, Python 3.12.13,
PyTorch 2.9.1+cu128, Node.js 24.18.0. The complete pinned model revisions and
inspected dependency versions appear in [THIRD_PARTY.md](../THIRD_PARTY.md).
A freshly created project virtual environment completed real model processing
on this machine. This does not establish reproduction on another machine.

A separate agent copied only the distributed frontend, installed its declared
dependencies, ran all 20 numerical checks against cloth and paper, and built the
application. It then installed a separate Chromium and completed actual layer
editing, save/reopen, correction, cancellation and export. The downloaded output
independently decoded to 64 H.264 frames with exact nominal video timestamps.
The optional author/audio cases were exercised separately with their declared
inputs. GitHub-hosted CI completed successfully on 2 December 2026, including
CPU media/geometry checks, real template decoding, 20 project/mask checks,
and both distribution builds. Model inference and browser video encoding are
verified separately on the local machine.

## Actual preparation

Both inputs use 64 consecutive source frames, 1224 × 1024, with a 49-point mesh
and 72 triangles. The current complete CLI path produced and decoded source,
visibility and design videos plus an editable package.

| Input | Preparation | Including native design rendering |
| --- | ---: | ---: |
| DOT C10 cloth, 256 checkpoint | 13.23 s | 19.71 s |
| DOT P01 paper, 256 checkpoint | 13.42 s | 20.55 s |

These are single runs, measured after input decoding. Downloads, installation,
browser use and unrelated concurrent work are excluded. The example timeline
is 12 fps; the dataset's original capture rate is unknown.

Acquire the exact source frames using the commands in [inputs.md](inputs.md).
With the Python environment active and downloaded weights in `.cache/models`:

```text
clingframe prepare .cache/inputs/dot-cloth-C10-cam001.mp4 --surface examples/dot-cloth.surface.json --checkpoint .cache/models/tapnextpp_ckpt.pt --mask examples/dot-cloth.mask.json --mask-checkpoint .cache/models/sam2.1_hiera_small.pt --art web/public/examples/design.png --output .cache/my-cloth-run
python scripts/check_real_project.py .cache/my-cloth-run .cache/inputs/dot-cloth-C10-cam001.annotations.json --output .cache/my-cloth-run/verification.json
```

For paper, use `dot-paper-P01-cam001.mp4`, its matching annotations, and
`examples/dot-paper.surface.json` / `examples/dot-paper.mask.json`. Choose a new
output directory. The checks decode the actual video, validate every triangle,
confirm visible artwork changes and measure protected-pixel differences.

## Preparation memory

One complete preparation of the same 64-frame cloth input, 1224 × 1024 pixels
and 49 query points, used the default 256 tracking model and SAM2.1 small.
The source and visibility outputs both decoded to all 64 expected frames.

| Measurement | Recorded value |
| --- | ---: |
| Process PyTorch peak allocated | 1,718,192,640 bytes / 1.600 GiB |
| Process PyTorch peak reserved | 2,143,289,344 bytes / 1.996 GiB |
| Whole-device sampled baseline after CUDA initialization | 4,180 MiB |
| Whole-device sampled maximum | 6,276 MiB |

The measurement initializes CUDA, synchronizes, resets PyTorch peak statistics,
calls the actual `clingframe.cli.prepare` function, synchronizes again and reads
`torch.cuda.max_memory_allocated()` and `torch.cuda.max_memory_reserved()`.
Its inputs and model paths match the preparation command above, with `--frames 64`
and without the optional artwork render. No tracking or masking outputs are
substituted. The resulting template preparation time was 13.04 seconds.

Whole-device memory comes from 52 `nvidia-smi --query-gpu=memory.used
--format=csv,noheader,nounits` samples, with a requested 200 ms interval plus
command execution time. These samples include other processes and driver
allocations and can miss short peaks. Their baseline difference cannot establish
exact process consumption. The PyTorch figures also exclude CUDA context and
other allocations outside its allocator. These measurements describe this
input on the tested 24 GB GPU; minimum VRAM and smaller-GPU compatibility remain
unverified.

## Motion error and scope

Published DOT point displacements are interpolated with SciPy's
`LinearNDInterpolator` on the reference-frame Delaunay triangulation. Results
include calibration and interpolation error; these are not direct annotations
at every model query. Confidence does not exclude difficult samples.

| Input and model resolution | Mean error | P95 | Maximum |
| --- | ---: | ---: | ---: |
| Cloth, 256 | 3.368 px | 11.142 px | 24.169 px |
| Paper, 256 | 2.367 px | 4.893 px | 15.794 px |
| Cloth, 512 | 5.130 px | 18.888 px | 49.232 px |
| Paper, 512 | 1.133 px | 2.246 px | 4.413 px |

Cloth evaluates 2,772 pairs: 44 queries across 63 non-reference frames. Its 364
excluded pairs are 49 reference-frame pairs and 5 queries outside the annotation
convex hull across 63 other frames. Paper evaluates 2,961 pairs; 175 are excluded
as 49 reference-frame pairs and 2 exterior queries across 63 frames. All four
model/input combinations have positive triangle areas in every frame.

These values use the current fitter on saved actual model tracks, checked on
2 December 2026. The fitter preserves trustworthy observations exactly. For
bounded invisible intervals, it estimates each frame's affine motion from its
visible anchors and applies PCHIP to the observations in those motion
coordinates. Endpoint motion uses continuously visible supporting points.
[Fitting semantics](project-format.md).

On the imported garment's actual 80-frame tracks, every triangle passes the
existing orientation condition; minimum double area is 14.933 px². The published
garment, both DOT inputs at both model resolutions, and newly imported cloth
also pass, with trusted observations unchanged. Garment point accuracy has no
annotation measurement.

The numerical tradeoff is explicit: relative to screen-coordinate PCHIP,
cloth256's hidden-point mean error changes from 4.151 to 5.689 px and its maximum
visibility-transition step from 1.820 to 5.298 px. Paper256's hidden-point mean
error changes from 4.039 to 3.403 px and its maximum transition step from 4.070
to 8.436 px. Hidden-point maxima are 10.779 and 6.619 px. Geometry validity does
not establish hidden-point accuracy or smooth playback. The distributed
prepared templates retain their recorded geometry; new preparations use the
current fitter.

The 512 checkpoint improves the paper result and degrades cloth. It remains an
optional explicit setting. Tracking quality on ordinary clothing, packaging,
hand occlusion and other capture conditions is still unverified.

## Visibility and compositing

SAM2.1 returns a mask for each source frame. The prepared mask's foreground
regions preserve original pixels during compositing. The video check measures
those regions after encoding, using strict white mask interiors eroded by a
9 × 9 kernel to exclude boundary compression artifacts. Acceptance limits are
mean RGB error ≤ 3 and P99 ≤ 12; both current runs pass.

Native and browser renderers interpolate confidence and use the same opacity
transition. Low-confidence source pixels are exactly preserved before encoding.
No annotated segmentation masks were supplied, so segmentation accuracy and
real hand-over-design quality have not been established.

## Actual browser output

An isolated Chromium instance loads the distributed project, changes image and
text layers, saves and reopens the actual downloaded archive, drags a mesh
vertex, checks undo/redo, cancels an export and downloads a completed video.
The test uses the real renderer, codecs and file contents. It does not substitute
network responses or model output.

Two MP4 exports independently decoded through PyAV contain **64/64 H.264 frames**,
1224 × 1024, duration **5.333333 seconds**. Every video timestamp equals `i / 12`.
Three separated frame samples confirm design changes within the mesh and mask.
The audio calibration export contains 48 kHz stereo AAC: a 440 Hz left signal
at 1–2 seconds and an 880 Hz right signal at 3–4 seconds. This explicitly generated
calibration signal tests timing and channel preservation, not speech or music
quality. The silent project exports no audio track.

Additional actual UI exports exercise a nonzero AAC track start and Opus in
WebM. The AAC export retains all 64 video frames and the source audio's
0.728667–5.336667 second decoded interval. The Opus export retains all 64 frames,
with a maximum video timestamp difference of 0.333 ms from the nominal timeline;
its decoded tail differs by 16 samples per channel. Both retain the explicitly
generated 440/880 Hz signals at 1.5–2.5 and 3.5–4.5 seconds with correct channel
separation. Vorbis output has not been independently exercised.

Run the browser checks and independent decoder using [web/README.md](../web/README.md#check).
The actual export path uses Mediabunny and WebCodecs with timestamped frames.
DOM geometry checks cover widths 1920, 1440, 1366, 1024, 768 and 390 pixels.
These cloth/paper browser checks use numerical and DOM observations. The scoped
garment frame inspection is documented below.

## Directly opened distribution

Alpha.1's single-file build embeds the application, two actual templates, sample PNG
and full runtime license notices in `Clingframe.html` (3,501,915 bytes). An
isolated Chromium opens a copy of only that file through `file://`, with no
server or security bypass flags. Both cloth and paper complete editing,
saving/reopening and video export. The license viewer and downloaded notice
file also pass. The request record contains zero HTTP requests and no page
errors.

Independent PyAV decoding confirms 64/64 H.264 frames, 1224 × 1024 resolution,
5.333333-second duration and zero nominal timestamp error for both videos.
Separated samples at frames 16, 32 and 48 confirm visible artwork changes
within the surface. Both saved projects contain a decodable 768 × 768 PNG.
The [standalone reproduction commands](../web/README.md#check) build and exercise
this actual distribution separately from the HTTP editor.

After publication, an independent agent anonymously downloaded the actual
[`v0.1.0-alpha.1` HTML attachment](https://github.com/WtxwNs/Clingframe/releases/download/v0.1.0-alpha.1/Clingframe.html)
from GitHub (HTTP 200, 3,501,915 bytes). It installed separate frontend test
dependencies and Chromium, then ran the file-protocol workflow using only that
downloaded HTML. Both real exports again retained all 64 frames, exact nominal
timestamps and visible design changes, with zero HTTP requests and page errors.
The 44,852-byte downloaded license notice matched the full application license
and all seven runtime dependency licenses and versions. The public static ZIP
and Python wheel also matched the locally verified packages byte for byte.
These are independent agent delivery checks on the same Windows machine;
external user adoption and other-machine compatibility remain unverified.

## Public HTTPS editor

On 2 December 2026, GitHub Pages published the prebuilt `gh-pages` branch at
https://wtxwns.github.io/Clingframe/. Alpha.3 deployment run `46872044477` completed successfully
from `be6d6e296a38465fc7d0aed98a9bc9ebccec6f1c`. The deployment uses `.nojekyll`
and requires no project CI build job.

On the same date, an actual check opened the HTTPS URL in Chromium without browser
security overrides. The page returned HTTP 200. It changed the garment label,
saved and reopened the downloaded project, downloaded its source credit, and
exported a complete video. PyAV decoded all 80 frames at 960 × 540 and
30000/1001 fps, duration 2.669333 seconds, maximum timestamp error 4.44e-16 seconds.
The video comment and downloaded notice exactly matched the saved `SOURCE.txt`.

The request record contains four HTTPS requests: page, JavaScript, CSS and the
selected garment template. All are same-origin static GETs. Local blob reads
remain in the browser; there were zero `/api` requests, uploads or page errors.
**Create surface** displayed the local author-service command and address, with
preparation controls unavailable on the hosted site. This verifies the public
editing route on the same Windows machine, without establishing external adoption.

After alpha.3 publication, an independent agent anonymously downloaded its
4,967,075-byte HTML, 3,312,204-byte static ZIP and 42,615-byte Python wheel.
Every attachment matches its locally verified artifact byte for byte. Both
archives pass ZIP integrity checks. The wheel's installed modules completed
actual 64-frame conversion in an isolated installation directory using the
existing separately installed dependencies. Anonymous API checks confirm the
repository is public and the release is published. These are delivery checks.

## Local service and failure cases

Real HTTP requests have exercised source upload, model preparation, concurrent
job rejection, progress polling, template download/decode and cancellation.
Uploaded and decoded size limits, concurrent upload rejection and cleanup of
failed uploads were checked with actual requests. Progress storage uses SQLite.
The reproduction helper is `scripts/check_studio_api.py`.

Python checks cover audio offsets and cropping, prompt validation, trustworthy
anchor requirements, invisible intervals, endpoint support, mesh inversion,
premultiplied alpha and foreground protection. Frontend checks cover actual
project contents, design layers, correction persistence and decoded mask data.

## Original-video clip authoring

Checked on 2 December 2026. The local studio accepted the complete licensed
Cooper Hewitt input: 40.573867 seconds, 1280 × 720, 30000/1001 fps. The user-selected
11.344666667–14.014-second interval produced 80 frames at 960 × 540. Independent
decoding verified all timestamps and compared five samples with original frames
340–419; mean absolute RGB differences were 1.64–1.83 on a 0–255 scale, within
the predeclared limit of 5. Conversion uses the requested size and frame rate.

Actual TAPNext++ and SAM2.1 processing then completed in 13.93 seconds after
input decoding, producing an 80-frame source, 80-frame mask and 49-point temporal
mesh. Every triangle retained positive area. Browser operation independently
completed original upload, clip selection, reference-frame and point selection,
model preparation, save/reopen, text editing, another save/reopen and export.
The final MP4 contains all 80 frames with maximum nominal timestamp error
4.44e-16 seconds. The same path on DOT cloth exports all 64 frames with zero
timestamp error and passes the existing design-change check at all three samples
(4,056, 4,240 and 3,656 changed pixels).

The authored garment's edited text changes 346, 337 and 179 eligible pixels at
the sampled frames. It does **not** pass the existing 500-pixel minimum. The
threshold and text were unchanged. Complete media output and editable persistence
are verified; this check does not establish the small marker's visual quality.
No new visual inspection was performed.

Real HTTP checks cover invalid intervals/rates, source bounds, decoded-memory
limits, client headers, host restriction and serial import completion. Media
checks include the actual final cloth frame, display rotation, VFR, video/audio
start offsets and clips before audio begins. VFR and audio timing inputs use
real garment frames with disclosed FFmpeg retiming and mathematical tones.
These are media calibration inputs. Nonzero-origin originals disable native
playhead selection with a clear explanation; relative numeric selection produces
a playable zero-origin clip. UI checks cover limits, stale selection clearing,
seek-state protection and returning to corner selection on a new clip.

With the real author service running, reproduce the HTTP/model path using
`python scripts/check_clip_studio.py --prepare`. For the real browser workflow,
set `CLINGFRAME_AUTHOR_VIDEO` to the complete Cooper Hewitt source and
`CLINGFRAME_AUTHOR_CASE=garment`, then run
`npm --prefix web run test:e2e -- author.spec.ts --grep "local author"`.
Decode the output with `web/scripts/check-export.py`; its `--require-design`
option retains the stated garment limitation. The supplied source acquisition
and selection files are documented in [inputs.md](inputs.md).

## Garment panel marker

Recorded on 21 November 2026. The real source is Cooper Hewitt's *Collections in
Motion: Folding Miyake Dress*, CC BY 3.0. The selected source frames 340–419 form
one continuous closeup: 80 frames, 960 × 540, 30000/1001 fps and 2.669333 seconds.
[Input, exact selections and command](inputs.md#cooper-hewitt-服装展开示范).

The actual default 256-model preparation with SAM2.1 small completed in 14.92
seconds, producing a 49-point mesh, foreground masks and a portable template.
The browser added white `FOLD / 01` and amber `FOLD / HERE` variants, saved each,
reopened each and exported all 80 H.264 frames. Maximum timestamp error was
4.44e-16 seconds. The source, mask and surface bytes remained unchanged by editing.
No motion corrections or additional model calls were used for either variant.

An independent agent visually inspected all 80 decoded frames in sequential
detail crops, plus selected full frames. The marker remains on the same raised
panel with no obvious sudden transfer onto a hand. Fingers increasingly cover
the text from frames 40–45; much of it stays hidden through frame 79. No obvious
white lettering was seen inside the fingers. This is frame inspection with
limited visibility, and cannot establish fine drift, pixel-level edge accuracy
or real-time playback quality. It supports the specific small panel-marker task;
general clothing, packaging and independent user adoption remain unverified.

The existing generic design-change check retains its 500-pixel minimum. The
white variant changes 910, 927 and 378 eligible pixels at frames 20, 40 and 60;
the third sample does **not** pass that criterion. The amber variant passes all
three samples. Media decoding and the scoped visual checks above are separate
evidence. The smaller visible portion at frame 60 is consistent with finger
occlusion, and the failed generic check has not been converted into a pass.

The public marker template includes its source credit. The editor's actual
export writes the complete notice into MP4 comment metadata, independently
read back through PyAV; saving and reopening preserve `SOURCE.txt` byte for byte.

After alpha.2 publication, an independent agent anonymously downloaded its
4,956,018-byte HTML and opened that file alone through `file://`. It changed
the garment text to `PUBLIC / 02`, saved and reopened the downloaded project,
downloaded the source notice, and exported an actual MP4. Independent PyAV
decoding found 80/80 frames at 960 × 540, 30000/1001 fps, 2.669333-second duration
and maximum timestamp error 4.44e-16 seconds. The video's comment, downloaded
notice and dialog text all matched the saved project's `SOURCE.txt`. Application
use produced zero HTTP requests and zero page errors. This is a delivery check
on the same Windows machine, with separate user adoption evidence still absent.

## Demonstration

The studio recording uses actual browser actions at their original speed. Its
editable project and exported composition are retained alongside an action
timeline. It demonstrates opening prepared footage, editing, playback, saving,
reopening and export. It does not depict GPU preparation as instantaneous.
See [the recording command](../web/README.md#record-the-real-demonstration).
