import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

import cv2
import numpy as np
from pydantic import BaseModel, Field, model_validator


class SurfaceRequest(BaseModel):
    name: str = Field(default="Untitled surface", min_length=1, max_length=200)
    reference_frame: int = Field(default=0, ge=0)
    corners: list[tuple[float, float]] = Field(min_length=4, max_length=4)
    grid_size: int = Field(default=7, ge=3, le=25)

    @model_validator(mode="after")
    def validate_corners(self):
        points = np.asarray(self.corners, dtype=np.float32)
        if not np.isfinite(points).all():
            raise ValueError("Surface corners must be finite pixel coordinates.")
        if not cv2.isContourConvex(points) or cv2.contourArea(points, oriented=True) <= 4:
            raise ValueError("Choose four convex corners in TL, TR, BR, BL order.")
        return self


class MaskRequest(BaseModel):
    points: list[tuple[float, float]] = Field(min_length=1)
    labels: list[int] = Field(min_length=1)
    mode: str = "foreground"

    @model_validator(mode="after")
    def validate_prompt(self):
        if len(self.points) != len(self.labels) or any(label not in (0, 1) for label in self.labels):
            raise ValueError("Every mask point needs a zero or one label.")
        if 1 not in self.labels or self.mode not in ("foreground", "surface"):
            raise ValueError("Choose foreground or surface mode and include a positive point.")
        return self


def grid(request: SurfaceRequest) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    size = request.grid_size
    axis = np.linspace(0, 1, size, dtype=np.float32)
    u, v = np.meshgrid(axis, axis)
    uv = np.stack([u, v], axis=-1).reshape(-1, 2)
    unit = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], dtype=np.float32)
    transform = cv2.getPerspectiveTransform(unit, np.asarray(request.corners, dtype=np.float32))
    xy = cv2.perspectiveTransform(uv[None], transform)[0]
    triangles = []
    for row in range(size - 1):
        for col in range(size - 1):
            a = row * size + col
            triangles.extend([[a, a + 1, a + size + 1], [a, a + size + 1, a + size]])
    return xy, uv, np.asarray(triangles, dtype=np.int32)


def pack_project(
    output: Path,
    source: Path,
    *,
    width: int,
    height: int,
    fps: float,
    request: SurfaceRequest,
    vertices: np.ndarray,
    uv: np.ndarray,
    triangles: np.ndarray,
    confidence: np.ndarray,
    occlusion: Path | None = None,
    tracking_source: str = "Google DeepMind TAPNext++",
    has_audio: bool = False,
    tracking_resolution: int | None = None,
) -> None:
    manifest = {
        "version": 1, "name": request.name, "width": width, "height": height,
        "fps": fps, "frame_count": len(vertices), "reference_frame": request.reference_frame,
        "source": "source.mp4", "surface": "surface.json",
        "tracking_model": tracking_source, "audio": "source" if has_audio else "silent",
    }
    surface = {
        "vertices": vertices.tolist(), "uv": uv.tolist(), "triangles": triangles.tolist(),
        "confidence": confidence.tolist(),
    }
    if tracking_resolution is not None:
        manifest["tracking_resolution"] = tracking_resolution
    if occlusion is not None:
        manifest["occlusion"] = "occlusion.mp4"
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "x", compression=ZIP_DEFLATED) as archive:
        archive.writestr("manifest.json", json.dumps(manifest, allow_nan=False))
        archive.writestr("surface.json", json.dumps(surface, allow_nan=False))
        archive.write(source, "source.mp4")
        if occlusion is not None:
            archive.write(occlusion, "occlusion.mp4")
