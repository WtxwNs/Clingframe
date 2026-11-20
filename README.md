# Clingframe

**Prepare the motion once. Make every design your own.**

Clingframe turns a moving surface in a video into an editable template. Put text
or artwork on the surface, reuse its deformation and visibility, and share the
template so someone else can create another version. Clothing designs, product
labels and graphics on physical props use the same surface representation.

[中文快速开始](docs/quickstart.zh-CN.md) · [Example template](web/public/examples/cloth.clingframe) · [Example artwork](web/public/examples/design.png) · [Project format](docs/project-format.md) · [Sources and licenses](THIRD_PARTY.md)

## Try a real surface

You need Node.js 22.12 or newer and a browser with WebGL 2. This route needs no
Python installation, model downloads or NVIDIA GPU.

```text
cd web
npm ci
npm run dev
```

Open **http://127.0.0.1:5173** and select **Try a real surface**. Add the included
[design.png](web/public/examples/design.png) as an image layer and keep a text
layer alongside it. Each layer has its own position, size, rotation and opacity;
you can hide, reorder or delete layers, then save the editable project.

The included cloth template is **722,630 bytes**, about **723 KB**. It contains
64 actual DOT camera frames, a TAPNext++ generated surface mesh and a SAM2.1
visibility mask. Its playback timeline is **12 fps / 5.33 seconds**. The original
camera capture rate has not been established; 12 fps is the demonstration's
chosen playback rate. [Input provenance](docs/inputs.md) records the source
frames and processing.

**Development status:** real model preparation, command-line video output and
the local HTTP upload-to-download workflow have run successfully. File-level
checks cover saved motion corrections and reopening the resulting package.
Twenty automated frontend checks include the real template, original PNG artwork,
multiple layers and project persistence.
Browser interaction and browser video export still need end-to-end acceptance.
A fresh Python environment has reproduced the model-to-video workflow on the
same Windows machine. Other machines and real user adoption remain unverified.

## What the template keeps

- The source video and its audio, when present.
- Surface coordinates, per-frame deformation and tracking confidence.
- A foreground visibility video when the author supplies a mask prompt.
- Multiple text and image layers, including their independent placement, opacity,
  visibility and order.
- Original and corrected meshes, with vertex keyframes, undo and redo in the editor.

The `.clingframe` file is a ZIP package. Recipients can reuse its motion without
running the tracking or segmentation models again. The local Python renderer
also accepts new artwork directly from an existing template.

Saved `editor.json` metadata uses version 2; the editor also reads version 1
designs. The video and surface manifest remains version 1. See the
[project format](docs/project-format.md) for the package structure and rendering
semantics.

Clingframe uses established tracking and segmentation components. Its product
focus is an author-to-recipient template workflow. Professional surface tracking
and compositing tools remain relevant alternatives; tracking superiority has
not been established.

## Prepare your own footage

The author service runs locally and requires an NVIDIA CUDA GPU. The measured
environment uses **Python 3.12.13, PyTorch 2.9.1+cu128 and an RTX 5090 Laptop GPU
with 24 GB VRAM**. A minimum VRAM requirement has not been established.

The following PowerShell commands start from the repository root. Install
[uv](https://docs.astral.sh/uv/getting-started/installation/) and Git first;
Node.js is also needed for the editor build. uv can obtain Python 3.12 when needed.

```powershell
uv venv --python 3.12 .venv
uv pip install --python .venv/Scripts/python.exe torch==2.9.1 torchvision==0.24.1 --index-url https://download.pytorch.org/whl/cu128
$env:SAM2_BUILD_CUDA = '0'
uv pip install --python .venv/Scripts/python.exe --no-build-isolation -e .
.\.venv\Scripts\python.exe -c "import torch; print(torch.__version__); print(torch.cuda.is_available())"
```

The CUDA check must print `True`. `SAM2_BUILD_CUDA=0` explicitly disables SAM2's
optional connected-components extension. Its CUDA model still runs; Clingframe
uses `apply_postprocessing=False`.

Download the official checkpoints separately:

```powershell
New-Item -ItemType Directory -Force .cache/models
curl.exe --fail --location --output .cache/models/tapnextpp_ckpt.pt https://storage.googleapis.com/dm-tapnet/tapnextpp/tapnextpp_ckpt.pt
curl.exe --fail --location --output .cache/models/sam2.1_hiera_small.pt https://dl.fbaipublicfiles.com/segment_anything_2/092824/sam2.1_hiera_small.pt
```

| Model | Download size | Purpose | License |
| --- | ---: | --- | --- |
| TAPNext++ checkpoint, 256 × 256 model input | 2.53 GB | Surface point tracking | Apache-2.0 |
| SAM2.1 Hiera small | 184 MB | Prompted visibility masks | Apache-2.0 |

The weights total approximately 2.72 GB; PyTorch and other dependencies require
additional downloads and disk space. Official sources and pinned code revisions
are listed in [THIRD_PARTY.md](THIRD_PARTY.md).

The recorded runs use `tapnextpp_ckpt.pt` from the `dm-tapnet` URL above and the
adapter setting `input_resolution=256`. Output tracks use the source video's
pixel coordinates.

Build the editor and start the studio from the repository root:

```powershell
npm --prefix web ci
npm --prefix web run build
.\.venv\Scripts\clingframe.exe studio --checkpoint .cache/models/tapnextpp_ckpt.pt --mask-checkpoint .cache/models/sam2.1_hiera_small.pt
```

Open **http://127.0.0.1:8768**. Upload a short video, choose a reference frame,
and select the surface corners in **top-left, top-right, bottom-right,
bottom-left** order. Add positive and negative mask points when needed. The mask
can identify the target surface or a foreground object. Prepare the surface,
then open its resulting template in the editor.

## Command-line preparation and rendering

With the Python environment active, use `clingframe` in the commands below.
PowerShell can also call `.\.venv\Scripts\clingframe.exe` directly. Preparation
accepts a surface JSON:

```json
{
  "name": "My surface",
  "reference_frame": 0,
  "corners": [[100, 100], [500, 100], [500, 400], [100, 400]],
  "grid_size": 7
}
```

Replace these example coordinates with the actual surface pixels in your video.
Save the selection as `surface.json`, then run:

```text
clingframe prepare input.mp4 --surface surface.json --checkpoint .cache/models/tapnextpp_ckpt.pt --output .cache/my-surface
```

An optional mask JSON contains `points`, matching `labels` (`1` for positive,
`0` for negative), and `mode` (`surface` or `foreground`). Add
`--mask mask.json --mask-checkpoint .cache/models/sam2.1_hiera_small.pt` to prepare
visibility. The output directory must be new. It receives the template, source
video, raw tracks and a timing report. `--art artwork.png` also renders an RGBA
artwork image during preparation.

To render the supplied original design from the prepared template:

```text
clingframe render web/public/examples/cloth.clingframe --art web/public/examples/design.png --output .cache/my-design.mp4
```

This command reuses the stored motion and visibility without model inference or
checkpoint files. It uses the installed Python package and runs on the CPU.
Artwork must be an RGBA image; it maps across the template's surface coordinates.
Choose a new output filename. The result is H.264/AAC MP4.

The CLI renders the image supplied with `--art`. Saved text, multi-layer
composition and browser blend settings use the editor's export path, whose
browser acceptance is still pending. The included PNG is generated by
`scripts/make_demo_art.py` using OpenCV geometry and Hershey lettering; you can
replace it with your own RGBA artwork.

## Measured result and limits

On the 64-frame cloth example, with a 7 × 7 grid at 1224 × 1024 resolution,
preparation took **14.82 seconds** and preparation plus artwork rendering took
**22.25 seconds** on the 24 GB RTX 5090 Laptop GPU. These are single-run timings
after the input video had been decoded; they exclude downloads, installation and
browser interaction. A separate real HTTP authoring run completed preparation
in **14.97 seconds** and passed upload, progress, download, video decoding and
cancellation checks.

A newly created Python 3.12.13 virtual environment on the same Windows machine
completed the full 64-frame model and rendering path in **16.27 seconds for
preparation / 22.57 seconds total**. Fourteen Python checks passed there. It reused
the downloaded weights and input footage; initial download costs are separate.

The fitted mesh had a median error of **1.85 pixels**, a 95th-percentile error of
**11.06 pixels** and a maximum error of **22.09 pixels** against interpolated DOT
correspondences. The calculation evaluated **2,772 pairs: 44 query points across
63 non-reference frames**. The 364 excluded pairs comprise **49 points on the
reference frame** and **315 pairs from five queries outside the reference
annotation convex hull across the other 63 frames**. Interpolation and calibration
error are included; these values are not direct ground truth at every query point.
Alignment can visibly drift. Segmentation accuracy has not been measured against
annotated masks. Current model-quality evidence covers this cloth sequence;
quality across other surface types remains unverified.

- Studio inputs must have a constant frame rate, fixed resolution, even width
  and height, and at least two frames. Its limits are **30 seconds**, **512 MB
  uploaded**, and **2 GiB decoded RGB data**. One upload/conversion and one
  preparation job run at a time. The CLI does not apply the studio's size limits.
- Audio export preserves a single mono or stereo track and its timing, converts
  it to 48 kHz AAC, and trims it to the exported video interval. Multiple audio
  tracks and surround layouts require an explicit conversion before import.
- Severe blur, weak texture, self-occlusion and surfaces turning away can defeat
  tracking. Insufficient reliable anchors or inverted triangles stop preparation.
- The editor implements real-time browser recording. Keep its tab visible during
  recording. Interactive playback, saving/reopening and recorded output remain
  pending acceptance; the command-line renderer provides the exercised export path.
- Installation and model execution have been checked in a new environment on
  the same Windows machine. Other machines and operating systems remain unverified.

## Development and licensing

Install the development extras for input acquisition and real HTTP checks:

```powershell
$env:SAM2_BUILD_CUDA = '0'
uv pip install --python .venv/Scripts/python.exe --no-build-isolation -e '.[dev]'
```

The extras declare `httpx`, `requests` and `remotezip`. With the environment active:

```text
python -m unittest discover -s tests -v
npm --prefix web test
npm --prefix web run build
```

Changes to geometry, media handling or the project format should include a
reproduction of the affected behavior. Keep model downloads and working footage
under `.cache/`. Share example footage only with a clear source and redistribution
permission. See [input provenance](docs/inputs.md) for the included example.

Clingframe source is licensed under [Apache-2.0](LICENSE). Dependencies, model
weights and source footage retain their own licenses; see
[THIRD_PARTY.md](THIRD_PARTY.md). Public release, independent user adoption and
repeat use have not yet been established.
