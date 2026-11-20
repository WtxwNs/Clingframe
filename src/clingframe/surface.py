from dataclasses import dataclass

import cv2
import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import spsolve


@dataclass(frozen=True)
class SurfaceSolution:
    reference_xy: np.ndarray
    vertices: np.ndarray
    confidence: np.ndarray
    triangles: np.ndarray


def _points(values: np.ndarray, name: str) -> np.ndarray:
    result = np.asarray(values, dtype=np.float64)
    if result.ndim != 2 or result.shape[1] != 2 or len(result) < 3:
        raise ValueError(f"{name} must contain at least three XY points.")
    if not np.isfinite(result).all():
        raise ValueError(f"{name} contains non-finite coordinates.")
    return result


def _areas(vertices: np.ndarray, triangles: np.ndarray) -> np.ndarray:
    a, b, c = (vertices[triangles[:, index]] for index in range(3))
    ab, ac = b - a, c - a
    return ab[:, 0] * ac[:, 1] - ab[:, 1] * ac[:, 0]


def _mesh(reference_xy: np.ndarray, triangles: np.ndarray) -> tuple[np.ndarray, np.ndarray, sparse.csr_matrix]:
    reference = _points(reference_xy, "Reference surface")
    raw = np.asarray(triangles)
    if raw.ndim != 2 or raw.shape[1] != 3 or len(raw) == 0 or not np.issubdtype(raw.dtype, np.integer):
        raise ValueError("Triangles must be a nonempty integer array with three vertex indices per row.")
    if np.any(raw < 0) or np.any(raw >= len(reference)):
        raise ValueError("A triangle references a missing surface vertex.")
    mesh = raw.astype(np.int64, copy=True)
    if len(np.unique(np.sort(mesh, axis=1), axis=0)) != len(mesh):
        raise ValueError("The surface contains duplicate triangles.")
    areas = _areas(reference, mesh)
    scale = max(1.0, float(np.max(np.ptp(reference, axis=0))))
    if np.any(np.abs(areas) <= scale * scale * 1e-10):
        raise ValueError("The reference surface contains an empty or nearly collinear triangle.")
    negative = areas < 0
    mesh[negative] = mesh[negative][:, [0, 2, 1]]
    edges = np.concatenate([mesh[:, [0, 1]], mesh[:, [1, 2]], mesh[:, [2, 0]]])
    edges, counts = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
    if np.any(counts > 2):
        raise ValueError("More than two surface triangles share an edge.")
    adjacency = sparse.csr_matrix(
        (np.ones(len(edges) * 2), (np.concatenate([edges[:, 0], edges[:, 1]]), np.concatenate([edges[:, 1], edges[:, 0]]))),
        shape=(len(reference), len(reference)),
    )
    if connected_components(adjacency, directed=False, return_labels=False) != 1:
        raise ValueError("A surface must be one connected mesh with no unused vertices.")
    degree = np.asarray(adjacency.sum(axis=1)).ravel()
    laplacian = sparse.eye(len(reference), format="csr") - sparse.diags(1.0 / degree) @ adjacency
    return reference, mesh, laplacian.tocsr()


def _check_orientation(reference: np.ndarray, vertices: np.ndarray, triangles: np.ndarray, frame_index: int | None = None) -> None:
    reference_areas = _areas(reference, triangles)
    actual_areas = _areas(vertices, triangles)
    if np.any(actual_areas <= np.maximum(reference_areas * 1e-5, 1e-8)):
        location = f" at frame {frame_index}" if frame_index is not None else ""
        raise ValueError(f"The surface folds over or becomes nearly edge-on{location}. Choose a shorter shot or correct the surface anchors.")


def solve_surface(
    reference_xy: np.ndarray,
    triangles: np.ndarray,
    tracks_xy: np.ndarray,
    confidence: np.ndarray,
    *,
    min_confidence: float = 0.6,
    regularization: float = 1.0,
    min_visible: int = 6,
) -> SurfaceSolution:
    reference, mesh, laplacian = _mesh(reference_xy, triangles)
    tracks = np.asarray(tracks_xy, dtype=np.float64)
    scores = np.asarray(confidence, dtype=np.float64)
    if tracks.ndim != 3 or tracks.shape[1:] != reference.shape or tracks.shape[0] == 0:
        raise ValueError("Tracks must have shape frames × reference vertices × 2.")
    if scores.shape != tracks.shape[:2] or not np.isfinite(scores).all() or np.any((scores < 0) | (scores > 1)):
        raise ValueError("Confidence must have shape frames × reference vertices with finite values from zero to one.")
    if not np.isfinite(tracks).all():
        raise ValueError("Tracks contain non-finite coordinates.")
    if not np.isfinite(min_confidence) or not 0 < min_confidence <= 1:
        raise ValueError("The confidence threshold must be greater than zero and at most one.")
    if not np.isfinite(regularization) or regularization <= 0:
        raise ValueError("Surface regularization must be a positive finite number.")
    if not isinstance(min_visible, int) or not 3 <= min_visible <= len(reference):
        raise ValueError("The required visible anchor count must be between three and the number of surface vertices.")

    penalty = (laplacian.T @ laplacian).tocsr()
    reference_center = reference.mean(axis=0)
    reference_scale = max(1.0, float(np.max(np.ptp(reference, axis=0))))
    design = np.column_stack([(reference - reference_center) / reference_scale, np.ones(len(reference))])
    output = np.empty_like(tracks)
    for frame_index, (positions, score) in enumerate(zip(tracks, scores, strict=True)):
        visible = score >= min_confidence
        if np.count_nonzero(visible) < min_visible:
            raise ValueError(f"Frame {frame_index} has too few trustworthy surface anchors. Select a more textured area, correct its anchors, or shorten the shot.")
        weights = np.where(visible, score * score, 0.0)
        root_weights = np.sqrt(weights[visible])
        affine, _, rank, _ = np.linalg.lstsq(design[visible] * root_weights[:, None], positions[visible] * root_weights[:, None], rcond=None)
        if rank < 3:
            raise ValueError(f"Trustworthy anchors at frame {frame_index} lie on one line. Select anchors across the whole surface.")
        baseline = design @ affine
        # 先移除整体 affine 运动，让 Laplacian 约束局部变形，保持平移和旋转。
        residual = positions - baseline
        system = sparse.diags(weights, format="csr") + regularization * penalty
        solved = baseline + spsolve(system.tocsc(), weights[:, None] * residual)
        if not np.isfinite(solved).all():
            raise ValueError(f"Surface fitting produced invalid coordinates at frame {frame_index}.")
        _check_orientation(reference, solved, mesh, frame_index)
        output[frame_index] = solved
    return SurfaceSolution(reference.copy(), output, scores.copy(), mesh)


def inverse_uv(
    reference_xy: np.ndarray,
    frame_vertices: np.ndarray,
    triangles: np.ndarray,
    frame_size: tuple[int, int],
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    reference, mesh, _ = _mesh(reference_xy, triangles)
    vertices = _points(frame_vertices, "Frame surface")
    if vertices.shape != reference.shape:
        raise ValueError("Frame and reference surfaces must have the same vertices.")
    if len(frame_size) != 2 or any(not isinstance(value, (int, np.integer)) or value < 1 for value in frame_size):
        raise ValueError("Frame size must contain positive integer height and width.")
    height, width = frame_size
    _check_orientation(reference, vertices, mesh)
    map_x = np.full((height, width), -1.0, dtype=np.float32)
    map_y = np.full((height, width), -1.0, dtype=np.float32)
    coverage = np.zeros((height, width), dtype=bool)
    for triangle in mesh:
        destination = vertices[triangle]
        x0, y0 = np.maximum(np.floor(destination.min(axis=0)).astype(np.int64), 0)
        x1, y1 = np.minimum(np.ceil(destination.max(axis=0)).astype(np.int64) + 1, [width, height])
        if x1 <= x0 or y1 <= y0:
            continue
        local_mask = np.zeros((y1 - y0, x1 - x0), dtype=np.uint8)
        polygon = np.rint((destination - [x0, y0]) * 256).astype(np.int32)
        cv2.fillConvexPoly(local_mask, polygon, 1, lineType=cv2.LINE_8, shift=8)
        transform = cv2.getAffineTransform(destination.astype(np.float32), reference[triangle].astype(np.float32))
        yy, xx = np.mgrid[y0:y1, x0:x1]
        coordinates = np.stack([xx, yy], axis=-1).astype(np.float32)
        mapped = cv2.transform(coordinates, transform)
        selected = local_mask.astype(bool)
        map_x[y0:y1, x0:x1][selected] = mapped[:, :, 0][selected]
        map_y[y0:y1, x0:x1][selected] = mapped[:, :, 1][selected]
        coverage[y0:y1, x0:x1] |= selected
    if not coverage.any():
        raise ValueError("The selected surface is outside this video frame.")
    return map_x, map_y, coverage


def composite_surface(
    frame_rgb: np.ndarray,
    reference_rgba: np.ndarray,
    map_x: np.ndarray,
    map_y: np.ndarray,
    coverage: np.ndarray,
    occlusion_mask: np.ndarray | None = None,
    shading: np.ndarray | None = None,
) -> np.ndarray:
    frame = np.asarray(frame_rgb)
    artwork = np.asarray(reference_rgba)
    if frame.ndim != 3 or frame.shape[2] != 3 or frame.dtype != np.uint8:
        raise ValueError("The video frame must be an RGB uint8 image.")
    height, width = frame.shape[:2]
    if artwork.ndim != 3 or artwork.shape[2] != 4 or min(artwork.shape[:2]) < 1 or artwork.dtype != np.uint8:
        raise ValueError("Artwork must be a nonempty RGBA uint8 image.")
    x, y = np.asarray(map_x, dtype=np.float32), np.asarray(map_y, dtype=np.float32)
    covered = np.asarray(coverage)
    if x.shape != (height, width) or y.shape != x.shape or not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError("Inverse maps must contain finite reference-pixel coordinates for every output pixel.")
    if covered.shape != x.shape or covered.dtype != bool:
        raise ValueError("Surface coverage must be a boolean image matching the video frame.")
    visibility = covered.astype(np.float32)
    if occlusion_mask is not None:
        occlusion = np.asarray(occlusion_mask, dtype=np.float32)
        if occlusion.shape != x.shape or not np.isfinite(occlusion).all() or np.any((occlusion < 0) | (occlusion > 1)):
            raise ValueError("Foreground occlusion must be a finite mask from zero to one matching the video frame.")
        visibility *= 1.0 - occlusion
    gain = np.ones_like(x)
    if shading is not None:
        gain = np.asarray(shading, dtype=np.float32)
        if gain.shape != x.shape or not np.isfinite(gain).all() or np.any((gain < 0) | (gain > 4)):
            raise ValueError("Shading must be a finite gain image from zero to four matching the video frame.")
    texture = artwork.astype(np.float32) / 255.0
    # 在重采样前使用 premultiplied alpha，保持透明边缘的正确颜色。
    texture[:, :, :3] *= texture[:, :, 3:4]
    warped = cv2.remap(texture, x, y, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    alpha = warped[:, :, 3] * visibility
    insert = warped[:, :, :3] * (visibility * gain)[:, :, None]
    result = frame.astype(np.float32) / 255.0 * (1.0 - alpha[:, :, None]) + insert
    return np.rint(np.clip(result, 0, 1) * 255).astype(np.uint8)
