# Foreground mask validation

Recorded on 2026-11-20 with the official SAM2.1 small checkpoint and SAM2 revision `2b90b9f5ceec907a1c18123530e92e794ad901a4`.

`clingframe.occlusion.propagate_foreground` accepts RGB `uint8` frames, positive/negative XY prompt points, an explicit reference frame, a checkpoint path and a project cache directory. It returns one binary `uint8` mask per frame: 255 selects the prompted object, and 0 selects its surroundings. Positive prompts can select either a foreground object or the target surface. For target-surface selection, `255 - mask` preserves everything outside that surface during compositing. The compositor consumes masks normalized to the interval 0–1.

The predictor runs the official forward and reverse propagation from the selected reference frame. The optional SAM2 connected-components postprocessing is disabled; it requires an additional compiled CUDA extension. Missing checkpoints, invalid prompts, non-finite outputs and incomplete propagation raise errors.

## Check the supplied footage

With the DOT C10 camera 001 example and model files downloaded into the project cache:

```powershell
$env:PYTHONPATH='src'
python tests/run_sam2_real.py --video .cache/inputs/dot-cloth-C10-cam001.mp4 --checkpoint .cache/models/sam2.1_hiera_small.pt --output .cache/probes/sam2-dot --point 768 397 --reference-frame 8
```

The current supplied input contains 64 actual camera frames at 1224 × 1024 pixels. The point `(768, 397)` lies on the cloth according to the dataset's projected surface annotations. Using reference frame 8 exercises both propagation directions. The checker requires a mask for every frame, positive-prompt inclusion and nonempty selected regions.

Execution on the documented Windows environment completed all 64 frames and passed these checks in both propagation directions.

The complete preparation workflow uses the default reference frame and mask configuration in `examples/`. Its actual timing, visibility checks and memory measurements are recorded in [validation.md](validation.md). Checkpoint size is 184,416,285 bytes.

The command saves actual masks as `target-mask.npz` and numerical results as `report.json`, including input dimensions, frame count and measured CUDA allocation. Its checks cover model execution, mask shape and values, positive-prompt inclusion and complete temporal coverage. Segmentation accuracy and visual quality require separate evidence.

The source dataset is [Deformable Object Tracking Dataset (DOT)](https://doi.org/10.13021/ORC2020/XXLVXM), released under CC0 1.0. The model code and checkpoint licenses are Apache 2.0, as specified by the [official SAM2 repository](https://github.com/facebookresearch/sam2).
