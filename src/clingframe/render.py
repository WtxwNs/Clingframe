import json
from collections.abc import Callable
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import cv2
import numpy as np

from clingframe.media import Video, read_video, write_video
from clingframe.surface import composite_surface, inverse_uv


def read_artwork(path: Path) -> np.ndarray:
    asset = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    if asset is None or asset.ndim != 3 or asset.shape[-1] != 4 or min(asset.shape[:2]) < 2:
        raise ValueError("Artwork must be a readable RGBA image at least two pixels wide and tall.")
    return cv2.cvtColor(asset, cv2.COLOR_BGRA2RGBA)


def render_frames(
    video: Video, vertices: np.ndarray, uv: np.ndarray, triangles: np.ndarray,
    artwork: np.ndarray, *, confidence: np.ndarray,
    confidence_threshold: float = 0.3, occlusion: np.ndarray | None = None,
    progress: Callable[[int, int], None] | None = None,
) -> np.ndarray:
    if vertices.ndim != 3 or vertices.shape[0] != len(video.frames) or vertices.shape[2] != 2:
        raise ValueError("The surface must contain XY coordinates for every video frame.")
    if uv.shape != vertices.shape[1:] or not np.isfinite(uv).all() or np.any((uv < 0) | (uv > 1)):
        raise ValueError("Surface texture coordinates must lie between zero and one.")
    if confidence.shape != vertices.shape[:2] or not np.isfinite(confidence).all() or np.any((confidence < 0) | (confidence > 1)):
        raise ValueError("Every surface vertex in every frame needs a finite confidence value from zero to one.")
    if occlusion is not None and occlusion.shape != video.frames.shape[:3]:
        raise ValueError("The occlusion mask must match every video frame.")
    height, width = video.frames.shape[1:3]
    texture_coordinates = uv * [artwork.shape[1] - 1, artwork.shape[0] - 1]
    rendered = np.empty_like(video.frames)
    for index, (frame, positions) in enumerate(zip(video.frames, vertices, strict=True)):
        mapping = inverse_uv(texture_coordinates, positions, triangles, (height, width), confidence=confidence[index])
        mask = occlusion[index].astype(np.float32) / 255 if occlusion is not None else None
        rendered[index] = composite_surface(
            frame, artwork, mapping, occlusion_mask=mask, confidence_threshold=confidence_threshold,
        )
        if progress is not None:
            progress(index + 1, len(video.frames))
    return rendered


def render_project(project: Path, artwork_path: Path, output: Path) -> None:
    if output.exists():
        raise FileExistsError(f"Output already exists: {output}. Choose a new file.")
    artwork = read_artwork(artwork_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(project) as archive, TemporaryDirectory(prefix=".clingframe-render-", dir=output.parent) as workspace:
        if sum(info.file_size for info in archive.infolist()) > 768 * 1024 * 1024:
            raise ValueError("The unpacked project exceeds 768 MB. Use a shorter video.")
        manifest = json.loads(archive.read("manifest.json"))
        if manifest["version"] != 1:
            raise ValueError("This project version is unsupported. Use a version 1 surface project.")
        surface = json.loads(archive.read(manifest["surface"]))
        source = Path(workspace) / "source.mp4"
        source.write_bytes(archive.read(manifest["source"]))
        video = read_video(source)
        if video.frames.shape[:3] != (manifest["frame_count"], manifest["height"], manifest["width"]):
            raise ValueError("The project video does not match its declared dimensions or frame count.")
        if abs(float(video.fps) - manifest["fps"]) > 1e-4:
            raise ValueError("The surface and video frame rates differ.")
        masks = None
        if "occlusion" in manifest:
            mask_path = Path(workspace) / "occlusion.mp4"
            mask_path.write_bytes(archive.read(manifest["occlusion"]))
            mask_video = read_video(mask_path)
            if mask_video.frames.shape != video.frames.shape or mask_video.fps != video.fps:
                raise ValueError("The occlusion video does not match the source video timeline.")
            masks = mask_video.frames[..., 0]
        frames = render_frames(
            video, np.asarray(surface["vertices"], dtype=np.float64),
            np.asarray(surface["uv"], dtype=np.float64), np.asarray(surface["triangles"]),
            artwork, confidence=np.asarray(surface["confidence"], dtype=np.float64), occlusion=masks,
            progress=lambda current, total: print(f"Rendering {current}/{total}", flush=True),
        )
        write_video(output, frames, video.fps, audio_source=source)
