from pathlib import Path
from collections.abc import Callable

import cv2
import numpy as np
import torch
from tapnet.tapnextpp.votsp2026.model import TAPNextPP


def track_surface(
    frames: np.ndarray,
    reference_xy: np.ndarray,
    checkpoint: Path,
    *,
    reference_frame: int = 0,
    input_resolution: int = 256,
    progress: Callable[[int, int], None] | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is required for surface preparation. Install CUDA-enabled PyTorch.")
    if not checkpoint.is_file():
        raise FileNotFoundError(f"TAPNext++ checkpoint is missing: {checkpoint}")
    if not 0 <= reference_frame < len(frames):
        raise ValueError("Reference frame is outside the video.")
    if input_resolution not in (256, 512):
        raise ValueError("Choose the 256 or 512 input resolution matching the downloaded checkpoint.")
    model = TAPNextPP.from_checkpoint(checkpoint, device="cuda", input_resolution=input_resolution)
    tracks = np.empty((len(frames), len(reference_xy), 2), dtype=np.float32)
    confidence = np.empty((len(frames), len(reference_xy)), dtype=np.float32)
    completed = 0
    # 两个方向分别初始化，避免跨越参考帧时继承错误的时间状态。
    directions = [range(reference_frame, len(frames)), range(reference_frame, -1, -1)]
    for direction in directions:
        state = None
        for frame_index in direction:
            bgr = cv2.cvtColor(frames[frame_index], cv2.COLOR_RGB2BGR)
            positions, visible, state = model.track_frame(
                bgr, reference_xy if state is None else None, state=state
            )
            if not np.isfinite(positions).all():
                raise ValueError(f"Tracking produced invalid coordinates at frame {frame_index}.")
            tracks[frame_index] = positions
            confidence[frame_index] = visible.astype(np.float32)
            completed += 1
            if progress is not None:
                progress(completed, len(frames) + 1)
    tracks[reference_frame] = reference_xy
    confidence[reference_frame] = 1
    return tracks, confidence
