from pathlib import Path
import io
import json
import time
import av
import numpy as np
from remotezip import RemoteZip

root = Path('.cache/inputs')
sequence = 'P01'
indices = list(range(450, 514))
url = 'https://dataverse.orc.gmu.edu/api/access/datafile/2842?format=original'
folder = root / sequence
folder.mkdir(parents=True, exist_ok=True)

# 使用 HTTP 范围读取，仅取得所选连续片段及校准资料。
with RemoteZip(url, timeout=60) as archive:
    def fetch(member):
        path = root / member
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            path.write_bytes(archive.read(member))
            time.sleep(1)
        return path

    calibration = fetch(f'{sequence}/cam_info/calib_info.txt')
    reference3d = fetch(f'{sequence}/coordinates/3d/frame{indices[0]:06d}_cam001.txt')
    records = []
    for index in indices:
        image = fetch(f'{sequence}/images/normal_view/frame{index:06d}_cam001.jpg')
        points = fetch(f'{sequence}/coordinates/2d/frame{index:06d}_cam001.txt')
        records.append(np.loadtxt(points, delimiter=','))
        print(f'Downloaded {sequence} frame {index}', flush=True)

raw = np.asarray(records)
ground3d = np.loadtxt(reference3d, delimiter=',')
fu, u0, v0, aspect = np.loadtxt(calibration, skiprows=1, usecols=(1, 2, 3, 4))[0]
projected = np.column_stack((fu * ground3d[:, 0] / ground3d[:, 2] + u0, fu * aspect * ground3d[:, 1] / ground3d[:, 2] + v0))
# 由官方三维点投影拟合坐标比例，再检验与标准比例的差异。
estimated_scale = float(np.sum(raw[0] * projected) / np.sum(raw[0] ** 2))
scale = round(estimated_scale * 2) / 2
error = float(np.max(np.abs(projected - raw[0] * scale)))
if scale <= 0 or error >= 1:
    raise ValueError(f'Calibration mismatch: scale={estimated_scale}, max error={error}')
points = raw * scale
reference_grid = points[0].reshape(13, 15, 2)
if np.diff(reference_grid[:, :, 0], axis=1).min() <= 0 or np.diff(reference_grid[:, :, 1], axis=0).min() <= 0:
    raise ValueError('Reference correspondence order does not match the published paper grid')
frames = []
for index in indices:
    with av.open(str(folder / f'images/normal_view/frame{index:06d}_cam001.jpg')) as image:
        frames.append(next(image.decode(video=0)).to_ndarray(format='rgb24'))
height, width = frames[0].shape[:2]
if not np.isfinite(points).all() or any(frame.shape != frames[0].shape for frame in frames):
    raise ValueError('Invalid coordinates or inconsistent image dimensions')
output_path = root / 'dot-paper-P01-cam001.mp4'
with av.open(str(output_path), 'w') as output:
    stream = output.add_stream('libx264', rate=12)
    stream.width, stream.height, stream.pix_fmt = width, height, 'yuv420p'
    for frame in frames:
        for packet in stream.encode(av.VideoFrame.from_ndarray(frame, format='rgb24')):
            output.mux(packet)
    for packet in stream.encode():
        output.mux(packet)
with av.open(str(output_path)) as video:
    if sum(1 for _ in video.decode(video=0)) != len(indices):
        raise ValueError('Encoded video frame count mismatch')
displacement = np.linalg.norm(points[-1] - points[0], axis=1)
metadata = {
    'source': url, 'sequence': sequence, 'object_class': 'Paper', 'camera': 'cam001',
    'license': 'CC0-1.0', 'frames': len(indices), 'source_frame_indices': indices,
    'size': [height, width, 3], 'playback_fps': 12, 'original_fps': None,
    'coordinate_scale': scale, 'estimated_coordinate_scale': estimated_scale,
    'annotation_grid_shape': [13, 15], 'surface_corner_point_indices': [0, 14, 194, 180],
    'mask_positive_point_index': 97,
    'scale_evidence': 'Official cam001 intrinsics project official 3D correspondences into image pixels',
    'max_projection_error_pixels': error, 'raw_points_by_frame': raw.tolist(),
    'points_by_frame': points.tolist(), 'mean_endpoint_displacement_pixels': float(displacement.mean()),
    'max_endpoint_displacement_pixels': float(displacement.max()),
}
(root / 'dot-paper-P01-cam001.annotations.json').write_text(json.dumps(metadata), encoding='utf-8')
print(json.dumps({key: value for key, value in metadata.items() if key not in ['raw_points_by_frame', 'points_by_frame']}), flush=True)
