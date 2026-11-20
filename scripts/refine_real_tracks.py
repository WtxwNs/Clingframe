import argparse
import json
from pathlib import Path
from zipfile import ZipFile

import av
import cv2
import numpy as np
from scipy.interpolate import LinearNDInterpolator
from scipy.spatial import Delaunay

from clingframe.surface import solve_surface


def gray_video(path):
    with av.open(str(path)) as video:
        return np.stack([frame.to_ndarray(format='gray') for frame in video.decode(video=0)])


def summary(values):
    values = np.asarray(values)
    if not values.size:
        return {'count': 0}
    return {'count': int(values.size), 'mean': float(values.mean()), 'median': float(np.median(values)), 'p95': float(np.percentile(values, 95)), 'max': float(values.max())}


parser = argparse.ArgumentParser()
parser.add_argument('--run', type=Path, default=Path('.cache/runs/cloth-model'))
parser.add_argument('--annotations', type=Path, default=Path('.cache/inputs/dot-cloth-C10-cam001.annotations.json'))
parser.add_argument('--output', type=Path, default=Path('.cache/runs/cloth-lk-review'))
args = parser.parse_args()
args.output.mkdir(exist_ok=False, parents=True)
with np.load(args.run / 'tracks.npz', allow_pickle=False) as saved:
    tracks, confidence, reference, triangles = (saved[key].copy() for key in ['tracks', 'confidence', 'reference', 'triangles'])
with ZipFile(args.run / 'template.clingframe') as archive:
    manifest = json.loads(archive.read('manifest.json'))
    original_mesh = np.asarray(json.loads(archive.read(manifest['surface']))['vertices'])
frames = gray_video(args.run / 'source.mp4')
assert len(frames) == len(tracks) == 64
ground = np.asarray(json.loads(args.annotations.read_text(encoding='utf-8'))['points_by_frame'])
assert ground.shape == (64, 225, 2)
ref_frame = manifest['reference_frame']
topology = Delaunay(ground[ref_frame])
expected = np.stack([reference + LinearNDInterpolator(topology, positions-ground[ref_frame])(reference) for positions in ground])
valid = np.isfinite(expected).all(axis=-1)
valid[ref_frame] = False
masks = gray_video(args.run / 'occlusion.mp4')
assert masks.shape == frames.shape
base_error = np.linalg.norm(tracks-expected, axis=-1)
report = {'input': str(args.run), 'evaluation': 'Same 64 frames and original 49 queries. DOT reference-plane displacement interpolation; no direct query-point ground truth or segmentation ground truth.', 'baseline_tracks': summary(base_error[valid]), 'baseline_mesh': summary(np.linalg.norm(original_mesh-expected, axis=-1)[valid]), 'experiments': []}

# 两种窗口分别保留局部细节及扩大低纹理支持区域，其余阈值相同。
for window in [21, 41]:
    observed = tracks.copy()
    accepted = np.zeros(confidence.shape, dtype=bool)
    forward_backward = np.full(confidence.shape, np.inf)
    eigenvalues = np.zeros(confidence.shape)
    corrections = np.zeros(confidence.shape)
    flags = cv2.OPTFLOW_USE_INITIAL_FLOW | cv2.OPTFLOW_LK_GET_MIN_EIGENVALS
    params = dict(winSize=(window, window), maxLevel=2, criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01), flags=flags, minEigThreshold=1e-4)
    for frame_index, frame in enumerate(frames):
        queries = reference.astype(np.float32).reshape(-1, 1, 2)
        initial = tracks[frame_index].astype(np.float32).reshape(-1, 1, 2)
        positions, forward_status, eigen = cv2.calcOpticalFlowPyrLK(frames[ref_frame], frame, queries, initial.copy(), **params)
        assert positions is not None and np.isfinite(positions).all()
        backward, backward_status, backward_eigen = cv2.calcOpticalFlowPyrLK(frame, frames[ref_frame], positions, queries.copy(), **params)
        assert backward is not None and np.isfinite(backward).all()
        residual = np.linalg.norm(backward[:, 0]-reference, axis=-1)
        correction = np.linalg.norm(positions[:, 0]-tracks[frame_index], axis=-1)
        inside = ((positions[:, 0] >= [window//2, window//2]) & (positions[:, 0] < [frame.shape[1]-window//2, frame.shape[0]-window//2])).all(axis=-1)
        trusted = forward_status[:, 0].astype(bool) & backward_status[:, 0].astype(bool) & (eigen[:, 0] >= 1e-4) & (backward_eigen[:, 0] >= 1e-4) & (residual <= 0.75) & (correction <= 24) & (confidence[frame_index] >= 0.6) & inside
        accepted[frame_index] = trusted
        observed[frame_index, trusted] = positions[trusted, 0]
        forward_backward[frame_index] = residual
        eigenvalues[frame_index] = eigen[:, 0]
        corrections[frame_index] = correction
    # 不可用局部观测不会替换 TAP；保留原模型观测，并单独记录来源和权重。
    weights = confidence * 0.7
    weights[accepted] = 1.0
    solution = solve_surface(reference, triangles, observed, weights)
    control = solve_surface(reference, triangles, tracks, weights)
    error = np.linalg.norm(solution.vertices-expected, axis=-1)
    observation_error = np.linalg.norm(observed-expected, axis=-1)
    a, b, c = (solution.vertices[:, triangles[:, k]] for k in range(3))
    ab, ac = b-a, c-a
    area = (ab[..., 0]*ac[..., 1]-ab[..., 1]*ac[..., 0])/2
    outside = np.zeros(accepted.shape, dtype=bool)
    mask_protected = np.zeros(accepted.shape, dtype=bool)
    for index, positions in enumerate(observed):
        outside[index] = Delaunay(ground[index]).find_simplex(positions) < 0
        xy = np.rint(positions).astype(int)
        xy[:, 0] = np.clip(xy[:, 0], 0, frames.shape[2]-1)
        xy[:, 1] = np.clip(xy[:, 1], 0, frames.shape[1]-1)
        mask_protected[index] = masks[index, xy[:, 1], xy[:, 0]] >= 250
    usable = accepted & valid
    result = {'window': window, 'minimum_eigenvalue': 1e-4, 'maximum_forward_backward_pixels': 0.75, 'maximum_correction_pixels': 24, 'accepted_nonreference': int(accepted.sum()-accepted[ref_frame].sum()), 'unavailable_nonreference': int((~accepted).sum()-(~accepted[ref_frame]).sum()), 'accepted_reference': int(accepted[ref_frame].sum()), 'accepted_per_frame': accepted.sum(axis=1).tolist(), 'accepted_observation_error': summary(observation_error[usable]), 'baseline_error_at_same_accepted_points': summary(base_error[usable]), 'fused_mesh_error': summary(error[valid]), 'accepted_worsened_over_3px': int(((observation_error-base_error > 3) & usable).sum()), 'accepted_improved_over_3px': int(((base_error-observation_error > 3) & usable).sum()), 'accepted_outside_annotation_hull': int((accepted & outside & valid).sum()), 'accepted_in_sam_protected_region': int((accepted & mask_protected & valid).sum()), 'background_check_scope': 'Convex-hull and predicted SAM-region checks only; neither is a background-label ground truth.', 'minimum_triangle_area': float(area.min()), 'forward_backward_accepted': summary(forward_backward[usable]), 'correction_accepted': summary(corrections[usable])}
    np.savez_compressed(args.output / f'window-{window}.npz', observed=observed, local_accepted=accepted, weights=weights, vertices=solution.vertices, forward_backward=forward_backward, eigenvalues=eigenvalues, corrections=corrections)
    report['experiments'].append(result)
    result['tap_only_same_weights_mesh_error'] = summary(np.linalg.norm(control.vertices-expected, axis=-1)[valid])
    print(json.dumps(result), flush=True)
(args.output / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
