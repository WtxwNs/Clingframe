from pathlib import Path
import json
import io
import time
import av
import numpy as np
from remotezip import RemoteZip
from contextlib import ExitStack

root = Path('.cache/inputs')
root.mkdir(parents=True, exist_ok=True)
url = 'https://dataverse.orc.gmu.edu/api/access/datafile/3425?format=original'
records = []
frame_count = 64
indices = list(range(450, 450 + frame_count))
# 通过标准 ZIP 库按范围读取原始相机图片和对应标注。
complete = all((root / f'C10/{folder}/frame{index:06d}_cam001.{extension}').exists() for index in indices for folder, extension in [('images/normal_view', 'jpg'), ('coordinates/2d', 'txt')])
with ExitStack() as resources:
    if not complete:
        archive = resources.enter_context(RemoteZip(url))
        (root / 'C10/calib_info.txt').write_bytes(archive.read('C10/cam_info/calib_info.txt'))
        ground3d = np.loadtxt(io.BytesIO(archive.read('C10/coordinates/3d/frame000450_cam001.txt')), delimiter=',')
        np.savetxt(root / 'C10/frame000450_cam001.3d.csv', ground3d, delimiter=',')
    calibration = (root / 'C10/calib_info.txt').read_bytes()
    camera = np.loadtxt(io.BytesIO(calibration), skiprows=1, usecols=(1, 2, 3, 4))[0]
    ground3d = np.loadtxt(root / 'C10/frame000450_cam001.3d.csv', delimiter=',')
    for index in indices:
        for suffix in ['images/normal_view', 'coordinates/2d']:
            extension = 'jpg' if suffix.startswith('images') else 'txt'
            member = f'C10/{suffix}/frame{index:06d}_cam001.{extension}'
            target = root / member
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists():
                target.write_bytes(archive.read(member))
                time.sleep(1)
        points = np.loadtxt(root / f'C10/coordinates/2d/frame{index:06d}_cam001.txt', delimiter=',')
        records.append(points.tolist())
        print('Downloaded frame', index, flush=True)
frames = []
for index in indices:
    with av.open(str(root / f'C10/images/normal_view/frame{index:06d}_cam001.jpg')) as image:
        frames.append(next(image.decode(video=0)).to_ndarray(format='rgb24'))
# 原始帧顺序保持不变，12 fps 仅为本地展示速度。
with av.open(str(root / 'dot-cloth-C10-cam001.mp4'), 'w') as output:
    stream = output.add_stream('libx264', rate=12)
    stream.width = frames[0].shape[1]
    stream.height = frames[0].shape[0]
    stream.pix_fmt = 'yuv420p'
    for array in frames:
        for packet in stream.encode(av.VideoFrame.from_ndarray(array, format='rgb24')):
            output.mux(packet)
    for packet in stream.encode():
        output.mux(packet)
raw = np.asarray(records)
fu, u0, v0, aspect = camera
projected = np.column_stack((fu * ground3d[:, 0] / ground3d[:, 2] + u0, fu * aspect * ground3d[:, 1] / ground3d[:, 2] + v0))
projection_error = float(np.max(np.abs(projected - raw[0] / 2)))
assert projection_error < 1.0, projection_error
metadata = {'source': url, 'sequence': 'C10', 'camera': 'cam001', 'license': 'CC0-1.0', 'frames': frame_count, 'source_frame_indices': indices, 'size': list(frames[0].shape), 'playback_fps': 12, 'original_fps': None, 'coordinate_scale': 0.5, 'scale_evidence': 'Verified against official 3D points projected through cam001 calibration', 'max_projection_error_pixels': projection_error, 'raw_points_by_frame': records, 'points_by_frame': (raw / 2).tolist()}
(root / 'dot-cloth-C10-cam001.annotations.json').write_text(json.dumps(metadata), encoding='utf-8')
print(json.dumps({'size': metadata['size'], 'first_points': records[0][:5]}))
