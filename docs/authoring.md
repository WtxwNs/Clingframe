# Prepare your own video

Clingframe prepares motion and visibility locally with TAPNext++ and SAM2.1.
The author service needs an NVIDIA CUDA GPU. The verified environment is
Windows, Python 3.12.13, PyTorch 2.9.1+cu128 and an RTX 5090 Laptop GPU with
24 GB VRAM. In a complete run on the included 64-frame cloth example, PyTorch
peaked at **1.60 GiB allocated** and **2.00 GiB reserved** with the default
tracking model and SAM2.1 small. These allocator figures exclude CUDA context,
driver and other application memory. They describe that clip; a minimum VRAM
requirement and operation on smaller GPUs have not been established.
[Measurement scope](validation.md#preparation-memory).

## Install

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), Git and
Node.js 22.12 or newer. Run these PowerShell commands from the repository root:

```powershell
uv venv --python 3.12 .venv
uv pip install --python .venv/Scripts/python.exe torch==2.9.1 torchvision==0.24.1 --index-url https://download.pytorch.org/whl/cu128
$env:SAM2_BUILD_CUDA = '0'
uv pip install --python .venv/Scripts/python.exe --no-build-isolation -e .
.\.venv\Scripts\python.exe -c "import torch; print(torch.__version__); print(torch.cuda.is_available())"
```

The CUDA check must print `True`. `SAM2_BUILD_CUDA=0` disables SAM2's optional
connected-components extension; the model still runs on CUDA. Clingframe uses
`apply_postprocessing=False`.

Download the official model weights:

```powershell
New-Item -ItemType Directory -Force .cache/models
curl.exe --fail --location --output .cache/models/tapnextpp_ckpt.pt https://storage.googleapis.com/dm-tapnet/tapnextpp/tapnextpp_ckpt.pt
curl.exe --fail --location --output .cache/models/sam2.1_hiera_small.pt https://dl.fbaipublicfiles.com/segment_anything_2/092824/sam2.1_hiera_small.pt
```

| Model | Download | Purpose |
| --- | ---: | --- |
| TAPNext++, 256 × 256 model input | 2.53 GB | Motion and point visibility |
| SAM2.1 Hiera small | 184 MB | Prompted surface or foreground masks |

The weights total about 2.72 GB. PyTorch and other dependencies need additional
downloads and disk space. Models, code revisions and licenses are recorded in
[THIRD_PARTY.md](../THIRD_PARTY.md).

## Use the local studio

```powershell
npm --prefix web ci
npm --prefix web run build
.\.venv\Scripts\clingframe.exe studio --checkpoint .cache/models/tapnextpp_ckpt.pt --mask-checkpoint .cache/models/sam2.1_hiera_small.pt
```

Open **http://127.0.0.1:8768**.

1. Upload a short video and choose a reference frame with a clear surface.
2. Select its corners in **top-left, top-right, bottom-right, bottom-left** order.
3. Add mask points if required. Positive points select an object; negative points
   exclude regions. Choose `surface` for the target or `foreground` for an occluder.
4. Prepare the surface, open the resulting template, and add image or text layers.
5. Adjust motion points when needed. Save the editable project or export a video.

The service listens on the local machine. One upload/conversion and one model
preparation job can run at a time. Cancellation stops the preparation process.

## Use the CLI

Activate the environment or call `.\.venv\Scripts\clingframe.exe` in PowerShell.
Save a selection in `surface.json`, using actual coordinates from your video:

```json
{
  "name": "My surface",
  "reference_frame": 0,
  "corners": [[100, 100], [500, 100], [500, 400], [100, 400]],
  "grid_size": 7
}
```

```text
clingframe prepare input.mp4 --surface surface.json --checkpoint .cache/models/tapnextpp_ckpt.pt --output .cache/my-surface
```

The output directory must be new. It receives `template.clingframe`, the source
video, raw point tracks and processing times. Add `--art artwork.png` to render
an RGBA artwork image during preparation.

An optional mask file contains `points`, corresponding `labels` (`1` positive,
`0` negative), and `mode` (`surface` or `foreground`). Add these arguments:

```text
--mask mask.json --mask-checkpoint .cache/models/sam2.1_hiera_small.pt
```

The supplied cloth and paper selections are in `examples/`; their exact input
acquisition commands are in [inputs.md](inputs.md).

Render another image from an existing template without model inference:

```text
clingframe render web/public/examples/cloth.clingframe --art web/public/examples/design.png --output .cache/my-design.mp4
```

This uses the installed Python package and runs on the CPU. The RGBA image maps
across the template's complete UV surface. The output is H.264 MP4, with AAC
audio when present. Saved text, multiple layers and blend settings are exported
through the browser editor.

## Optional 512 model

The adapter also supports the distinct official 512 checkpoint:

```powershell
curl.exe --fail --location --output .cache/models/tapnextpp_512.ckpt https://storage.googleapis.com/gresearch/tapnextpp/tapnextpp_512.ckpt
```

Supply this checkpoint with `--tracking-resolution 512` to `prepare` or `studio`.
It adds a 2.53 GB download. Higher input resolution improved the recorded paper
sequence and degraded the cloth sequence; it is an explicit choice. See
[validation.md](validation.md) for both results.

## Input requirements

- One continuous shot. Select an interval without an edit or camera cut; surface
  coordinates describe one physical panel through that continuous motion.
- Constant frame rate, fixed resolution, even width and height, at least two frames.
- Studio limits: 30 seconds, 512 MB uploaded, 2 GiB decoded RGB data. Shortening
  footage or reducing resolution lowers preparation memory. The CLI does not
  apply the studio size limits.
- One mono or stereo audio track. Authoring preserves its offset, resamples to
  48 kHz AAC and trims to the video interval. Select a single track and channel
  layout before importing other audio configurations.
- A surface with enough reliable observations. Severe blur, weak texture,
  self-occlusion and surfaces turning away can defeat tracking. Unsupported
  geometry or missing observations produce explicit errors.

The tested installation uses a fresh virtual environment on the same Windows
machine. Other machines and operating systems require independent reproduction.
