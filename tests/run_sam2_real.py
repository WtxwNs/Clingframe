import argparse
import json
from pathlib import Path
from time import perf_counter

import cv2
import numpy as np
import torch

from clingframe.occlusion import SAM2_REVISION, propagate_foreground


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--video", type=Path, required=True)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--point", type=float, nargs=2, required=True)
    parser.add_argument("--reference-frame", type=int, default=8)
    args = parser.parse_args()
    capture = cv2.VideoCapture(str(args.video))
    if not capture.isOpened():
        raise RuntimeError(f"Cannot decode video: {args.video}")
    expected = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    frames = []
    while True:
        success, frame = capture.read()
        if not success:
            break
        frames.append(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    capture.release()
    if len(frames) != expected or not frames:
        raise RuntimeError(f"Decoded {len(frames)} of {expected} expected frames.")
    video = np.stack(frames)
    args.output.mkdir(parents=True, exist_ok=True)
    torch.cuda.reset_peak_memory_stats()
    started = perf_counter()
    masks = propagate_foreground(
        video,
        np.asarray([args.point], dtype=np.float32),
        np.asarray([1], dtype=np.int32),
        checkpoint_path=args.checkpoint,
        work_dir=args.output,
        reference_frame=args.reference_frame,
    )
    torch.cuda.synchronize()
    elapsed = perf_counter() - started
    if masks.shape != video.shape[:3] or masks.dtype != np.uint8 or not np.isin(masks, [0, 255]).all():
        raise AssertionError("SAM2 output violates the binary mask contract.")
    x, y = np.rint(args.point).astype(int)
    if masks[args.reference_frame, y, x] != 255:
        raise AssertionError("The positive prompt pixel is outside the selected target mask.")
    pixel_counts = np.count_nonzero(masks, axis=(1, 2))
    if np.any(pixel_counts == 0):
        raise AssertionError("The selected target disappeared during this integration input.")
    np.savez_compressed(args.output / "target-mask.npz", masks=masks)
    report = {
        "input": str(args.video.resolve()),
        "sam2_revision": SAM2_REVISION,
        "checkpoint": str(args.checkpoint.resolve()),
        "checkpoint_bytes": args.checkpoint.stat().st_size,
        "frames_shape": list(video.shape),
        "reference_frame": args.reference_frame,
        "positive_point_xy": args.point,
        "mode": "target-surface; occlusion is 255 minus target mask",
        "selected_pixels_by_frame": pixel_counts.tolist(),
        "seconds": round(elapsed, 3),
        "peak_cuda_allocated_bytes": torch.cuda.max_memory_allocated(),
        "torch": torch.__version__,
        "gpu": torch.cuda.get_device_name(),
        "verification": "Real model propagation, forward and reverse, shape, binary output, prompt inclusion and nonempty masks. No visual review or ground-truth segmentation accuracy claim.",
    }
    (args.output / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
