# Surface project format

A `.clingframe` file is a standard ZIP archive. Version 1 stores a constant-frame-rate
source video and a triangle mesh for every decoded frame. A prepared project can
be rendered independently of the tracking and segmentation models.

## Required files

`manifest.json` identifies the source video and surface data. Paths refer to ZIP
members. Consumers should read named members through their ZIP library and apply
size limits before decompression.

```json
{
  "version": 1,
  "name": "My surface",
  "width": 1224,
  "height": 1024,
  "fps": 12,
  "frame_count": 64,
  "reference_frame": 0,
  "source": "source.mp4",
  "surface": "surface.json",
  "tracking_model": "Google DeepMind TAPNext++",
  "audio": "silent",
  "occlusion": "occlusion.mp4"
}
```

The optional `occlusion` member points to a grayscale video with the same frame
count, dimensions and frame rate. White pixels preserve the original footage;
black pixels allow artwork. Intermediate values represent partial exclusion.
Source audio, when present, remains in the source video; `audio` is `source`.

The JSON named by `surface` contains:

| Field | Shape | Meaning |
| --- | --- | --- |
| `vertices` | frames × vertices × 2 | Pixel X/Y positions, origin at the top left |
| `uv` | vertices × 2 | Artwork coordinates from 0 to 1, origin at the top left |
| `triangles` | triangles × 3 | Integer indices into each frame's vertex array |
| `confidence` | frames × vertices | Observation confidence from 0 to 1 |

All numbers must be finite. Every frame has the same vertices and connectivity.
Triangles have positive signed area in screen coordinates. The current adapter
records TAPNext++ visibility as 0 or 1; these values do not certify geometric
accuracy. Surface preparation preserves every observation whose confidence is
at least 0.6 at its exact tracked coordinates. For an invisible interval with
observations on both sides, SciPy PCHIP interpolates the pixel X and Y coordinates
using up to two nearest observations on each side. It preserves the confidence
values recorded by the tracker.

An invisible interval at the beginning or end of a clip uses affine motion from
one fixed set of supporting vertices that stay visible throughout that interval
and its nearby observations. The missing vertex keeps its nearest observed
offset from this affine motion. At least six noncollinear visible anchors are
required in every frame; endpoint prediction additionally requires six
continuously visible supporting anchors. A vertex with no trustworthy observation,
insufficient support, or any folded or nearly edge-on output triangle stops
preparation with an error.

This interpolation preserves tracker localization errors and does not denoise
visible observations. Missing motion is an estimate; fast deformation and long
occlusions can remain inaccurate. On the evaluated cloth256 sequence, invisible
point error had a mean of 4.151 pixels and a maximum of 8.844 pixels; preserving
observations trades away part of spatial smoothing's denoising effect. The
paper256 visibility-switch maximum step was 4.070 pixels. These are DOT annotation
displacement-interpolation checks, which include calibration/interpolation error,
not a guarantee for other videos. Complete coordinates, visible/invisible segment
statistics and triangle checks are reproducible with
`scripts/check_temporal_fit.py` and the input acquisition instructions in
[inputs.md](inputs.md).

Frame `i` covers source time `[i / fps, (i + 1) / fps)`. The browser uses the
decoded source frame's media timestamp to select both geometry and occlusion.

Both renderers interpolate confidence within each triangle. By default, values
at or below 0.3 preserve the source; values at or above 0.45 allow the design's
full opacity. Between those bounds, opacity uses `t * t * (3 - 2 * t)` with
`t = (confidence - 0.3) / 0.15`. Foreground exclusion and the design's own alpha
multiply this opacity. The browser can store a different confidence threshold
in its editing settings. Confidence affects visibility; it does not adjust
vertex positions or certify tracking accuracy.

## Editing metadata

The standard `surface` member contains the final geometry to render. A project
with motion corrections additionally includes:

- `surface.original.json`: the prepared geometry before corrections.
- `motion.json`: version 1, `base_surface: "surface.original.json"`, and keyframes
  containing integer `frame`, integer `vertex`, and pixel displacement `dx`, `dy`.

Keyframes are relative to the original geometry. Each control vertex uses linear
time interpolation and a zero displacement constraint at the reference frame.
The editor evaluates a compact Wendland displacement field in UV coordinates,
with support radius 0.45, through `ml-matrix`. It validates every resulting frame.
On reopening, it verifies that the stored final geometry agrees with the editing
metadata. Clearing corrections restores the original geometry.

`editor.json` and image members hold editable creative content. Its versioned
schema is implemented by the browser's project reader. Consumers rendering a new
image through the CLI use the canonical mesh and their supplied image.

## Source credit

Optional `SOURCE.txt` is a UTF-8 source-credit notice of at most 64 KiB. It can
contain the source creator, title, URL, license and description of changes. The
editor displays it as plain text, provides its original bytes as a download,
preserves it when saving, and writes its text into the exported video's comment
metadata. Invalid UTF-8 and oversized notices produce explicit errors. Retain the
credit alongside shared media when a destination removes video metadata.

The garment example also carries `provenance.json`, identifying its original
continuous frame interval and processing. Unknown project members remain in
saved projects.

## Render a different image

```text
clingframe render template.clingframe --art artwork.png --output design.mp4
```

The CLI accepts RGBA artwork, maps its complete image into surface UV coordinates,
applies the stored visibility mask, and preserves source audio. It uses normal
alpha composition. Browser text, layer composition and blend settings belong to
the browser editor's export path. Rendering an existing project requires no
model checkpoint or model inference.

The source is the authoritative implementation. This development format has not
yet completed a public compatibility release.
