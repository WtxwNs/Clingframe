from pathlib import Path
from uuid import uuid4

import cv2
import numpy as np
import torch
from sam2.build_sam import build_sam2_video_predictor


SAM2_REVISION = "2b90b9f5ceec907a1c18123530e92e794ad901a4"
SAM2_CHECKPOINT_URL = "https://dl.fbaipublicfiles.com/segment_anything_2/092824/sam2.1_hiera_small.pt"
SAM2_MODEL_CONFIG = "configs/sam2.1/sam2.1_hiera_s.yaml"


def propagate_foreground(
    frames_rgb: np.ndarray,
    points_xy: np.ndarray,
    point_labels: np.ndarray,
    *,
    checkpoint_path: str | Path,
    work_dir: str | Path,
    reference_frame: int = 0,
    device: str = "cuda",
) -> np.ndarray:
    frames = np.asarray(frames_rgb)
    points = np.asarray(points_xy, dtype=np.float32)
    labels = np.asarray(point_labels)
    if frames.ndim != 4 or frames.shape[-1] != 3 or min(frames.shape[:3]) < 1 or frames.dtype != np.uint8:
        raise ValueError("Foreground propagation requires a nonempty RGB uint8 video with shape frames × height × width × 3.")
    count, height, width = frames.shape[:3]
    if points.ndim != 2 or points.shape[1] != 2 or len(points) == 0 or not np.isfinite(points).all():
        raise ValueError("Foreground prompts must contain finite XY pixel coordinates.")
    if np.any(points < 0) or np.any(points[:, 0] >= width) or np.any(points[:, 1] >= height):
        raise ValueError("A foreground prompt lies outside the reference video frame.")
    if labels.shape != (len(points),) or not np.isin(labels, [0, 1]).all() or not np.any(labels == 1):
        raise ValueError("Foreground prompt labels must be zero or one and include at least one foreground point.")
    if not isinstance(reference_frame, int) or not 0 <= reference_frame < count:
        raise ValueError("The foreground reference frame is outside the video.")
    checkpoint = Path(checkpoint_path).resolve()
    if not checkpoint.is_file() or checkpoint.stat().st_size == 0:
        raise FileNotFoundError(f"SAM2.1 checkpoint is missing or empty: {checkpoint}. Run the model setup command.")
    compute_device = torch.device(device)
    if compute_device.type == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA was requested for foreground tracking but is unavailable. Install a compatible PyTorch CUDA build.")
    if compute_device.type not in {"cuda", "cpu"}:
        raise ValueError("Foreground tracking supports explicitly selected CUDA or CPU devices.")

    directory = Path(work_dir).resolve() / f"sam2-frames-{uuid4().hex}"
    directory.mkdir(parents=True, exist_ok=False)
    # 官方 predictor 使用 JPEG 目录；所有中间帧保存在调用方指定的工程缓存目录。
    for frame_index, frame in enumerate(frames):
        path = directory / f"{frame_index:06d}.jpg"
        if not cv2.imwrite(str(path), cv2.cvtColor(frame, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 95]):
            raise OSError(f"Could not write foreground-tracking frame {frame_index} to {path}.")

    predictor = build_sam2_video_predictor(
        SAM2_MODEL_CONFIG,
        str(checkpoint),
        device=str(compute_device),
        apply_postprocessing=False,
        vos_optimized=False,
    )
    masks = np.empty((count, height, width), dtype=np.uint8)
    completed = np.zeros(count, dtype=bool)
    with torch.inference_mode(), torch.autocast(device_type=compute_device.type, dtype=torch.bfloat16, enabled=compute_device.type == "cuda"):
        state = predictor.init_state(
            video_path=str(directory),
            offload_video_to_cpu=True,
            offload_state_to_cpu=False,
            async_loading_frames=False,
        )
        predictor.add_new_points_or_box(
            state,
            frame_idx=reference_frame,
            obj_id=1,
            points=points,
            labels=labels.astype(np.int32),
            normalize_coords=True,
        )
        directions = [False, True] if reference_frame > 0 else [False]
        for reverse in directions:
            for frame_index, object_ids, logits in predictor.propagate_in_video(state, start_frame_idx=reference_frame, reverse=reverse):
                if list(object_ids) != [1] or tuple(logits.shape) != (1, 1, height, width):
                    raise RuntimeError("SAM2 returned an unexpected object or mask shape.")
                values = logits[0, 0].float().cpu().numpy()
                if not np.isfinite(values).all():
                    raise RuntimeError(f"SAM2 returned non-finite foreground scores at frame {frame_index}.")
                masks[frame_index] = (values > 0).astype(np.uint8) * 255
                completed[frame_index] = True
    if not completed.all():
        missing = np.flatnonzero(~completed).tolist()
        raise RuntimeError(f"Foreground propagation omitted video frames: {missing}.")
    if not masks[reference_frame].any():
        raise RuntimeError("The foreground selection produced an empty mask. Add a foreground point inside the object and try again.")
    return masks
