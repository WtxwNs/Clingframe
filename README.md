# Clingframe

**Turn moving surfaces into editable video mockups.**

[![Actual Clingframe browser workflow](docs/media/preview.webp)](docs/media/clingframe-studio.webm)

[Watch the 42-second recording](docs/media/clingframe-studio.webm) · [Open its editable design](docs/media/demo-design.clingframe) · [See the exported video](docs/media/design.mp4)

The animation is an eight-second excerpt at original speed. The full recording
shows actual editing, playback, saving, reopening and export with prepared footage.

Put your artwork and text into real footage, keep the surface's movement and
foreground visibility, and share the result as an editable template. Prepare
the motion once on a local GPU; anyone with a supported browser can create
another design and export its video.

For creators making design variations, merchandise previews and graphics on
physical props. Templates keep the footage, motion, masks and separate design
layers together in one `.clingframe` file.

[中文快速开始](docs/quickstart.zh-CN.md) · [Prepare your footage](docs/authoring.md) · [Results and reproduction](docs/validation.md) · [Project format](docs/project-format.md)

## Try it with real footage

**[Download Clingframe.html](https://github.com/WtxwNs/Clingframe/releases/download/v0.1.0-alpha.1/Clingframe.html)**
(3.50 MB), then open it in a current desktop Chrome or Edge. Choose a real cloth
or paper template. The application, both templates, artwork and licenses are
contained in that one file.

1. Change the text, choose **Add sample artwork**, or add your own image.
2. Play the video. Adjust each layer's position, size, rotation, opacity and order.
3. Select **Export video** for a finished video, or save the project so someone
   else can change the design and reuse the motion.

This route needs **no account, installation, web server or model download**.
Opened projects and artwork stay in your browser. Both included templates have
been edited, saved, reopened and exported directly from the downloaded HTML,
with zero HTTP requests. The browser needs WebGL 2 and WebCodecs encoding
support; actual export has been checked in Chromium on Windows.

To run from source with **Node.js 22.12+**, execute `npm --prefix web ci` and
`npm --prefix web run dev`, then open **http://127.0.0.1:5173**.
The [release](https://github.com/WtxwNs/Clingframe/releases/tag/v0.1.0-alpha.1)
also contains a static bundle for HTTP/HTTPS hosting and the Python package.

The examples contain actual camera footage from the CC0 DOT dataset. Both are
64 frames at 1224 × 1024, played at 12 fps. The original camera capture rate is
unknown; 12 fps is the explicitly chosen demonstration timeline. They are
technical cloth and paper footage. [Sources and processing](docs/inputs.md).

| Editable example | Download | Model preparation |
| --- | ---: | --- |
| [Moving cloth](web/public/examples/cloth.clingframe) | 706 KB | TAPNext++ and SAM2.1 |
| [Deforming paper](web/public/examples/paper.clingframe) | 1.23 MB | Same processing path |

## What you can keep editing

- **Design layers:** multiple images and text, independent transformations,
  visibility, ordering and blending.
- **Motion:** drag tracked vertices at particular frames, undo or redo changes,
  and keep the original geometry in the saved project.
- **Visibility:** reuse the prepared foreground mask and tracking confidence.
- **The finished video:** export every source frame at its exact timestamp,
  with the original audio packets. Export speed does not change the timeline.

Browser export uses WebCodecs through Mediabunny. Silent and AAC projects produce
H.264 MP4; Opus or Vorbis projects produce VP9 WebM. Unsupported encoders produce
an explicit error. The exercised MP4 workflow preserved all 64 frames and
precise stereo audio timing. [Check details](docs/validation.md).

## Bring your own video

The local authoring studio accepts a video, four surface corners and optional
mask prompts. TAPNext++ supplies motion; SAM2.1 supplies surface or foreground
masks. The studio produces a portable template that the browser can edit.

Preparation has been exercised on an **RTX 5090 Laptop GPU with 24 GB VRAM**.
The default model weights total about **2.72 GB**, plus Python dependencies.
The [authoring guide](docs/authoring.md) contains the complete installation,
download and studio commands, input limits and CLI usage.

You can also render a new image from a prepared template on the CPU:

```text
clingframe render web/public/examples/cloth.clingframe --art web/public/examples/design.png --output .cache/my-design.mp4
```

This command uses the installed Python package and stored motion. It does not
run a tracking model. Browser text and multi-layer compositions use browser export.

## Where it fits

Professional tools such as Mocha PowerMesh and Resolve Surface Tracker already
provide surface tracking and compositing. Clingframe focuses on **a reusable
open template that another person can customize in a browser**. Its contribution
is the complete preparation, correction, editing, sharing and export workflow.
Tracking superiority has not been established. See the
[product rationale and source references](docs/selection.md).

The same format carries motion for different surfaces. It is a documented ZIP
containing JSON geometry, video, masks and editable assets. Developers can read
the [format](docs/project-format.md), reuse the Python rendering functions, or
build a template-producing workflow around the CLI.

## Quality and limits

Actual checks cover local model preparation, HTTP upload and cancellation,
browser layer editing, saved/reopened motion corrections and complete exported
video/audio. A separate agent reproduced installation in a fresh environment on
the same Windows machine. Real user adoption and use on other machines remain
unverified.

The default model's mean interpolation error is **3.36 pixels on cloth** and
**2.38 pixels on paper**; the maximums are **24.17** and **15.79 pixels**.
These are two specific 1224 × 1024 sequences, measured against interpolated
published annotations. Segmentation accuracy has no annotated-mask measurement.
The [validation record](docs/validation.md) includes exclusions, both model
resolutions and the fitting tradeoff.

Weak texture, blur, large folds and surfaces turning away can cause drift or
prevent preparation. Inspect your footage and use motion corrections where
needed. The studio accepts constant-frame-rate clips up to 30 seconds, 512 MB
uploaded and 2 GiB decoded RGB data. A minimum inference VRAM requirement has
not been measured.

## Develop and contribute

See [CONTRIBUTING.md](CONTRIBUTING.md) for the actual checks and a reproducible
way to report a footage or editing problem. Useful contributions include
permitted example footage, reproducible failure cases, browser compatibility
checks and integrations that consume the project format.

Clingframe source is [Apache-2.0](LICENSE). Dependencies, model weights and media
keep their own licenses. [Third-party notices](THIRD_PARTY.md) include the MPL-2.0
Mediabunny source location and the licenses distributed with the editor.
