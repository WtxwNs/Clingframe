# Clingframe

**English** · [简体中文](README.zh-CN.md)

**Turn moving surfaces into editable video mockups.**

[![Actual garment footage and exported surface marker](docs/media/garment-preview.webp)](docs/media/garment-marker.mp4)

[Open the editor](https://wtxwns.github.io/Clingframe/) · [See the full-frame result](docs/media/garment-marker.mp4) · [34-second editor walkthrough](docs/media/garment-studio.webm)

The preview shows a 2.669-second detail crop at original speed: a marker moves
with a garment panel and fingers cover part of the lettering. Footage:
[Cooper Hewitt, CC BY 3.0](examples/garment-SOURCE.txt); added tracking and text.
The walkthrough records actual garment editing, saving, reopening, source-credit
viewing and export. Its [saved project](docs/media/garment-panel-02.clingframe)
and [complete export](docs/media/garment-panel-02.mp4) are included.

Put your artwork and text into real footage, keep the surface's movement and
foreground visibility, and share the result as an editable template. Prepare
the motion once on a local GPU; anyone with a supported browser can create
another design and export its video.

For creators making design variations, merchandise previews and graphics on
physical props. Templates keep the footage, motion, masks and separate design
layers together in one `.clingframe` file.

[中文快速开始](docs/quickstart.zh-CN.md) · [Prepare your footage](docs/authoring.md) · [Results and reproduction](docs/validation.md) · [Project format](docs/project-format.md)

## Try it with real footage

**[Open Clingframe in your browser](https://wtxwns.github.io/Clingframe/)**
using a current desktop Chrome or Edge. Choose **Try garment marker**, cloth
or paper. No account, installation or model download is needed to edit a template.

1. Change the text, choose **Add sample artwork**, or add your own image.
2. Play the video. Adjust each layer's position, size, rotation, opacity and order.
3. Select **Export video** for a finished video, or save the project so someone
   else can change the design and reuse the motion.

Opened projects and artwork stay in your browser. The online garment workflow
has completed editing, saving/reopening and full export over HTTPS. Its requests
only fetched the page, application assets and selected example; no project upload
or author API request occurred. The browser needs WebGL 2 and WebCodecs encoding
support; actual export has been checked in Chromium on Windows.

For offline use, **[download Clingframe.html](https://github.com/WtxwNs/Clingframe/releases/download/v0.1.0-alpha.3/Clingframe.html)**
and open it directly. The 4.97 MB file contains the editor, all three templates,
artwork and full license notices. All three template workflows completed through
that file with zero HTTP requests.

Try a [real template handoff](docs/try-a-template.md): create your own design,
save its project, and let a recipient make another version using the same motion.
You can voluntarily [report what happened](https://github.com/WtxwNs/Clingframe/issues/new?template=template-reuse.yml),
including an unfinished attempt or a task the result did not serve.

To run from source with **Node.js 22.12+**, execute `npm --prefix web ci` and
`npm --prefix web run dev`, then open **http://127.0.0.1:5173**.
The [release](https://github.com/WtxwNs/Clingframe/releases/tag/v0.1.0-alpha.3)
also contains a static bundle for HTTP/HTTPS hosting and the Python package.

The cloth and paper examples contain actual camera footage from the CC0 DOT dataset. Both are
64 frames at 1224 × 1024, played at 12 fps. The original camera capture rate is
unknown; 12 fps is the explicitly chosen demonstration timeline. They are
technical cloth and paper footage. [Sources and processing](docs/inputs.md).

The garment marker uses 80 consecutive frames of a Cooper Hewitt folding
demonstration, 960 × 540, at the original 30000/1001 fps. Its CC BY 3.0 source
credit stays in the project and the exported video's comment metadata. Use
**Source credit** to save the attribution when sharing your composition.

| Editable example | Download | Model preparation |
| --- | ---: | --- |
| [Garment panel marker](web/public/examples/garment.clingframe) | 1.09 MB | TAPNext++ and SAM2.1, including finger occlusion |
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
- **Source credit:** view and save an included `SOURCE.txt`; video export keeps
  it in the comment metadata and project saves retain its original bytes.

Browser export uses WebCodecs through Mediabunny. Silent and AAC projects produce
H.264 MP4; Opus or Vorbis projects produce VP9 WebM. Unsupported encoders produce
an explicit error. The exercised MP4 workflow preserved all 64 frames and
precise stereo audio timing. [Check details](docs/validation.md).

## Bring your own video

The local authoring studio lets you select a shot from an original video and
confirm its resolution and frame rate before selecting four surface corners
and optional mask prompts. TAPNext++ supplies motion; SAM2.1 supplies surface or foreground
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

The default model's mean interpolation error is **3.37 pixels on cloth** and
**2.37 pixels on paper**; the maximums are **24.17** and **15.79 pixels**.
These are two specific 1224 × 1024 sequences, measured against interpolated
published annotations. Segmentation accuracy has no annotated-mask measurement.
The [validation record](docs/validation.md) includes exclusions, both model
resolutions and the fitting tradeoff.

Weak texture, blur, large folds and surfaces turning away can cause drift or
prevent preparation. Use one continuous shot and keep scene cuts outside the
selected clip. Inspect your footage and use motion corrections where
needed. The studio accepts original uploads up to 512 MB and converts a chosen
interval to the frame rate and size you select. Prepared clips are limited to
30 seconds and 2 GiB decoded RGB data. A minimum inference VRAM requirement has
not been measured.

The garment example establishes a small panel marker in one closeup. Its partly
occluded white text falls below the generic 500-pixel design-change criterion at
one sampled frame; that check remains unpassed. Media decoding and scoped visual
review are documented separately. Broad clothing, packaging and segmentation
quality remain unverified.

## Develop and contribute

See [CONTRIBUTING.md](CONTRIBUTING.md) for the actual checks and a reproducible
way to report a footage or editing problem. Useful contributions include
permitted example footage, reproducible failure cases, browser compatibility
checks and integrations that consume the project format.

Clingframe source is [Apache-2.0](LICENSE). Dependencies, model weights and media
keep their own licenses. [Third-party notices](THIRD_PARTY.md) include the MPL-2.0
Mediabunny source location and the licenses distributed with the editor.
