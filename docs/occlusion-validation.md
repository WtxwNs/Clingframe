# Foreground mask validation

Recorded on 2026-11-20 with the official SAM2.1 small checkpoint and SAM2 revision `2b90b9f5ceec907a1c18123530e92e794ad901a4`.

`clingframe.occlusion.propagate_foreground` accepts RGB `uint8` frames, positive/negative XY prompt points, an explicit reference frame, a checkpoint path and a project cache directory. It returns one binary `uint8` mask per frame: 255 selects the prompted object, and 0 selects its surroundings. Positive prompts can select either a foreground object or the target surface. For target-surface selection, `255 - mask` preserves everything outside that surface during compositing. The compositor consumes masks normalized to the interval 0–1.

The predictor runs the official forward and reverse propagation from the selected reference frame. The optional SAM2 connected-components postprocessing is disabled; it requires an additional compiled CUDA extension. Missing checkpoints, invalid prompts, non-finite outputs and incomplete propagation raise errors.

## Reproduce the recorded inference

With the DOT C10 camera 001 example and model files downloaded into the project cache:

```powershell
$env:PYTHONPATH='src'
python tests/run_sam2_real.py --video .cache/inputs/dot-cloth-C10-cam001.mp4 --checkpoint .cache/models/sam2.1_hiera_small.pt --output .cache/probes/sam2-dot --point 768 397 --reference-frame 8
```

The input contains 16 actual camera frames at 1024 × 1224 pixels. The point `(768, 397)` lies on the cloth according to the dataset's projected surface annotations. Using reference frame 8 exercises both propagation directions. The model returned a mask for every frame, included the positive prompt and selected between 150,067 and 150,237 pixels per frame.

On an NVIDIA GeForce RTX 5090 Laptop GPU with PyTorch `2.9.1+cu128`, model construction, frame preparation and propagation took 2.950 seconds. Peak allocated CUDA memory was 737,806,848 bytes. Checkpoint size was 184,416,285 bytes. These measurements describe this short input and this environment.

The command saves the actual masks as `target-mask.npz` and numerical results as `report.json`. This check establishes model execution, mask shape and values, positive-prompt inclusion and complete temporal coverage. It does not establish segmentation accuracy or visual quality. No visual inspection was performed.

The source dataset is [Deformable Object Tracking Dataset (DOT)](https://doi.org/10.13021/ORC2020/XXLVXM), released under CC0 1.0. The model code and checkpoint licenses are Apache 2.0, as specified by the [official SAM2 repository](https://github.com/facebookresearch/sam2).
