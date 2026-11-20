# Actual demonstration files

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
