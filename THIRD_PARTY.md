# Third-party sources and notices

Checked on 20–21 November and 2 December 2026 against the installed package metadata, distributed
license files and the official model and dataset sources identified below.
Clingframe's own source uses [Apache-2.0](LICENSE).

## Model code and separately downloaded weights

| Component | Pinned source revision | Selected weight | Source and weight license |
| --- | --- | --- | --- |
| Google DeepMind TAPNext++ / TAPnet | `ceedd60bb9f6c9f7c74796e4445aff6c6ddf7c9b` | Default `tapnextpp_ckpt.pt`, 2,532,282,370 bytes; optional `tapnextpp_512.ckpt`, 2,532,283,010 bytes | Apache-2.0 |
| Meta SAM2.1 | `2b90b9f5ceec907a1c18123530e92e794ad901a4` | `sam2.1_hiera_small.pt`, 184,416,285 bytes | Apache-2.0 |

The [official TAPnet README](https://raw.githubusercontent.com/google-deepmind/tapnet/main/README.md)
explicitly assigns Apache-2.0 to its listed pretrained checkpoints, including
TAPNext++. Its copyright notice is **Copyright 2022–2026 Google LLC**. Its
checkpoint table links `tapnextpp_ckpt.pt` from `dm-tapnet` and identifies the
256 × 256 model. Clingframe defaults to `input_resolution=256`. Both the 256 and
512 checkpoints have completed the actual cloth and paper preparation paths;
their results differ by input. The bundled cloth example uses the 256 model.

The [official SAM2 README](https://raw.githubusercontent.com/facebookresearch/sam2/main/README.md)
identifies the SAM2.1 checkpoints and their Apache-2.0 license. The installed SAM2
distribution also includes `LICENSE_cctorch` for its optional BSD-3-Clause
connected-components code. Clingframe disables that extension during installation
and disables the corresponding postprocessing in the predictor.

Official weight downloads:

- [TAPNext++ checkpoint used by Clingframe](https://storage.googleapis.com/dm-tapnet/tapnextpp/tapnextpp_ckpt.pt)
- [TAPNext++ optional 512 checkpoint](https://storage.googleapis.com/gresearch/tapnextpp/tapnextpp_512.ckpt)
- [SAM2.1 Hiera small checkpoint](https://dl.fbaipublicfiles.com/segment_anything_2/092824/sam2.1_hiera_small.pt)

Weights are downloaded into the ignored `.cache/models` directory. They are not
embedded in the source repository, browser application or `.clingframe` example.
The model packages are installed from the pinned upstream revisions; their
original license files remain part of those installed distributions.

## Included example footage

`web/public/examples/cloth.clingframe` and `paper.clingframe` contain derived
videos from **Deformable Object Tracking Dataset (DOT)**, sequences C10 and P01,
camera cam001, normal-light frames 450–513. Source imagery and published correspondence data are supplied under
**CC0-1.0** by the [George Mason University Dataverse record](https://doi.org/10.13021/ORC2020/XXLVXM).

Dataset authors: **Xinyuan Li, Yu Guo, Yubei Tu, Yu Ji, Yanchen Liu, Jinwei Ye and
Changxi Zheng**. Associated work: *Textureless Deformable Object Tracking with
Invisible Markers*, ICCP 2024.

Each example's source frames were encoded as a 12 fps H.264 demonstration video.
TAPNext++ generated its 49-point temporal mesh and SAM2.1 generated its visibility
mask. Temporal interpolation fills unavailable mesh observations. The model files are absent from the template. The playback rate describes
the demonstration timeline; the original acquisition frame rate has not been
confirmed. Processing and annotation details appear in [docs/inputs.md](docs/inputs.md).

The RoboTAP stencil demonstration was downloaded for local media checks
into `.cache/inputs`. The [TAPnet license statement](https://raw.githubusercontent.com/google-deepmind/tapnet/main/README.md)
identifies RoboTAP videos as **CC BY 4.0**. Attribution: **Google DeepMind and the
RoboTAP authors**, *RoboTAP: Tracking Arbitrary Points for Few-Shot Visual
Imitation*, ICRA 2024. Its official source is recorded in
[docs/inputs.md](docs/inputs.md). This footage is used for local media validation;
it is not included in the bundled cloth template.

`web/public/examples/garment.clingframe` and the garment demonstration media use
**Collections in Motion: Folding Miyake Dress**, by **Cooper Hewitt**, published
12 February 2014, under [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/).
[Original video](https://www.youtube.com/watch?v=Sw2gyvEQkQU) and
[reviewed license record](https://commons.wikimedia.org/wiki/File:Collections_in_Motion-_Folding_Miyake_Dress.webm).
Changes: continuous source frames 340–419, resizing to 960 × 540, H.264 encoding
at the original 30000/1001 fps, omitted audio, generated tracking and foreground
masks, and added editable text. The animated preview crops the marked panel and
places the actual source and exported frames beside each other at original speed.
The project includes `SOURCE.txt` and `provenance.json`; preserve the credit and
license link when sharing this footage or compositions derived from it.

## Included original artwork

`web/public/examples/design.png` is an original Clingframe design generated by
[`scripts/make_demo_art.py`](scripts/make_demo_art.py). The script draws geometric
shapes and Hershey lettering through OpenCV. The artwork and its generation script
are distributed under the project's [Apache-2.0 license](LICENSE). The PNG is a
768 × 768 RGBA image and can be used as a layer or as CLI rendering input.

## Python dependencies

These are the installed versions in the fresh Python environment used for the
recorded reproduction on 20 November 2026, with imageio-ffmpeg added and inspected
on 2 December. The project requirements permit later compatible versions;
this table records that inspected environment.

| Direct package | Inspected version | Package source license |
| --- | --- | --- |
| NumPy | 2.5.4 | BSD-3-Clause; distribution also declares 0BSD, MIT, Zlib and CC0-1.0 |
| SciPy | 1.18.1 | BSD-3-Clause |
| opencv-python | 5.1.0.95 | MIT packaging; Apache-2.0 OpenCV library |
| PyAV (`av`) | 19.0.2 | BSD-3-Clause |
| imageio-ffmpeg | 0.7.0 | BSD-2-Clause Python package; bundled FFmpeg has separate terms |
| PyTorch (`torch`) | 2.9.1+cu128 | BSD-3-Clause |
| TorchVision | 0.24.1+cu128 | BSD-3-Clause |
| einops | 0.8.2 | MIT |
| Pydantic | 2.14.4 | MIT |
| FastAPI | 0.165.0 | MIT |
| Uvicorn | 0.54.0 | BSD-3-Clause |
| python-multipart | 0.0.34 | Apache-2.0 |
| TAPnet | 0.1.0, revision above | Apache-2.0 |
| SAM-2 | 1.0, revision above | Apache-2.0; optional component notice described above |

The optional `.[dev]` group declares these input-acquisition and HTTP-check tools:

| Development package | Inspected version | Declared license |
| --- | --- | --- |
| httpx | 0.28.1 | BSD-3-Clause |
| requests | 2.34.2 | Apache-2.0 |
| remotezip | 0.12.6 | MIT |

The package manager installs these dependencies and their transitive dependencies.
Their wheel files, Python environments and native libraries are not included in
the Clingframe source tree. Installed distributions retain their own license
files and third-party notices. This table describes package source licenses;
native dependencies can carry additional terms.

In particular, the installed `opencv-python` wheel includes its MIT
`LICENSE.txt` and an extensive `LICENSE-3RD-PARTY.txt`. PyAV and OpenCV use FFmpeg
libraries. FFmpeg's applicable LGPL/GPL terms depend on its build configuration
and enabled components; see the [official FFmpeg license explanation](https://ffmpeg.org/legal.html).
The current encoder uses `libx264` through PyAV. This repository does not contain
a redistributed FFmpeg binary bundle. A separately packaged native application
would need notices and corresponding source information for the exact libraries
it ships.

The local clip importer invokes the FFmpeg executable supplied by the installed
`imageio-ffmpeg` wheel. The inspected Windows executable identifies itself as
FFmpeg 7.1 essentials from gyan.dev, configured with GPL and version-3 components.
It is installed separately as a dependency and is not embedded in Clingframe's
source, Python wheel or browser distribution. The dependency's
[upstream source and binary provenance](https://github.com/imageio/imageio-ffmpeg)
describe platform-specific binaries and their sources. Redistributors bundling
that executable must retain the applicable FFmpeg notices and source obligations.

## Browser runtime dependencies

The editor build incorporates the following packages. Versions and notices were
read from `web/node_modules` and are represented in `web/package-lock.json`.

| Package | Version | Copyright notice | License |
| --- | --- | --- | --- |
| fflate | 0.8.3 | Copyright (c) 2026 Arjun Barrett | MIT |
| ml-matrix | 6.15.1 | Copyright (c) 2014 Michaël Zasso | MIT |
| is-any-array | 3.0.0 | Copyright (c) 2018 cheminfo | MIT |
| ml-array-rescale | 2.0.0 | Copyright (c) 2017 mljs | MIT |
| ml-array-min | 2.0.0 | Copyright (c) 2017 mljs | MIT |
| ml-array-max | 2.0.0 | Copyright (c) 2017 ml.js | MIT |

The build also includes **Mediabunny 1.66.2**, Copyright (c) 2026-present,
Vanilagy and contributors, under **MPL-2.0**. Clingframe uses its unmodified
package to decode and encode timestamped video frames and reuse encoded audio.
Its source is available in the [published npm source package](https://registry.npmjs.org/mediabunny/-/mediabunny-1.66.2.tgz)
and the [corresponding upstream revision](https://github.com/Vanilagy/mediabunny/tree/1f09bdd456b6e238fc53d1fa32b23bc9c49edacb).
The complete license is included in `web/public/licenses/mediabunny-MPL-2.0.txt`
and the built editor's `licenses/mediabunny-MPL-2.0.txt`. Mediabunny's source
retains its MPL terms and copyright notices. The separately authored Clingframe
files retain the project's Apache-2.0 license.

The following MIT license text applies to each package and its corresponding
copyright notice in the MIT table above. Retain these notices with distributions of the browser
bundle that include this code.

> Permission is hereby granted, free of charge, to any person obtaining a copy
> of this software and associated documentation files (the "Software"), to deal
> in the Software without restriction, including without limitation the rights
> to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
> copies of the Software, and to permit persons to whom the Software is
> furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all
> copies or substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
> IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
> FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
> AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
> LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
> OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
> SOFTWARE.

Build and test tools are resolved separately by the npm lockfile and Python
environment. Their distributed license files remain with those installations.
The interface uses system fonts; no font binaries are bundled.
