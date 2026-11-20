# Actual demonstration files

`garment-studio.webm` records 33.72 seconds of actual editor operation:
843 frames, 1440 × 1000, 25 fps. It opens the prepared garment template,
plays the white marker, changes it to amber `FOLD / 02`, plays the edited result,
saves and reopens the project, displays the source credit, and exports all frames.
Playback and export waits remain at actual speed. No editing or subtitles were
applied to the recording. It starts from already prepared tracking data.

`garment-panel-02.clingframe` is the actual project saved during that recording.
`garment-panel-02.mp4` is its complete browser export: 80 H.264 frames,
960 × 540, 30000/1001 fps and 2.669333 seconds. The complete source notice
remains in its comment metadata. The video and saved project retain the credit
below; additional user edits should be described when redistributing them.

`garment-preview.webp` contains all 80 actual source/export frames from the
garment marker case at original speed (2,669 ms after millisecond rounding).
Each side uses the same pixel crop `(70, 60, 390, 300)`, resized to 420 × 315.
The 840 × 390 presentation includes labels and a visible source credit. The
full-frame result is `garment-marker.mp4`; its reusable project is
`../../web/public/examples/garment.clingframe`.

Footage: **Collections in Motion: Folding Miyake Dress**, by **Cooper Hewitt**,
12 February 2014. [Original source](https://www.youtube.com/watch?v=Sw2gyvEQkQU),
[CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). Changes: continuous
source frames 340–419, resizing, re-encoding at original speed, omitted audio,
generated tracking and masks, and editable text. The preview adds a detail crop
and comparison layout. [Complete credit](../../examples/garment-SOURCE.txt).

Reproduce the preview from the actual export:

```text
python scripts/make_garment_preview.py web/public/examples/garment.clingframe docs/media/garment-marker.mp4 docs/media/garment-preview.webp
```

`clingframe-studio.webm` records 41.88 seconds of actual editor operation:
1047 frames, 1440 × 1000, original speed. No footage was replaced, accelerated
or filled in manually. It opens already prepared templates; model preparation
is documented separately.

`preview.webp` is the recorded interval from 12 to 20 seconds, resized to
960 × 667, sampled at 10 fps and encoded as animated WebP. Its 80 frames retain
the original eight-second duration. `scripts/make_demo_preview.py` reproduces
the excerpt from the full recording.

`demo-design.clingframe` is the actual project saved during the recording.
`design.mp4` is the corresponding browser export: 64 H.264 frames, 1224 × 1024,
12 fps, 5.333333 seconds. Independent decoding verifies the frame count,
timestamps and design changes at separated times.

The cloth and paper camera footage comes from the CC0 Deformable Object Tracking
Dataset, by Xinyuan Li, Yu Guo, Yubei Tu, Yu Ji, Yanchen Liu, Jinwei Ye and Changxi
Zheng. [Input provenance](../inputs.md) records original frames and calibration.
The application and original design artwork use the project's Apache-2.0
license. Third-party dependency notices are in [THIRD_PARTY.md](../../THIRD_PARTY.md).
