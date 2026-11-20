import json
from pathlib import Path
import numpy as np
from clingframe.project import SurfaceRequest, grid, pack_project

root = Path('.cache/inputs')
annotation = json.loads((root / 'dot-cloth-C10-cam001.annotations.json').read_text(encoding='utf-8'))
vertices = np.asarray(annotation['points_by_frame'], dtype=np.float32)
assert vertices.shape == (64, 225, 2)
reference = vertices[0].reshape(15, 15, 2)
# 标注顺序按行递增，直接采用全部已发布坐标。
assert np.all(np.diff(reference[:, :, 0], axis=1) > 0)
assert np.all(np.diff(reference[:, :, 1], axis=0) > 0)
request = SurfaceRequest(name='DOT annotated surface — renderer check', corners=vertices[0, [0, 14, 224, 210]].tolist(), grid_size=15)
_, uv, triangles = grid(request)
# confidence 标记坐标是否存在；不表示模型置信度或遮挡判定。
valid = np.isfinite(vertices).all(axis=-1).astype(np.float32)
assert np.all(valid == 1)
pack_project(root / 'dot-annotated-renderer.clingframe', root / 'dot-cloth-C10-cam001.mp4', width=1224, height=1024, fps=12, request=request, vertices=vertices, uv=uv, triangles=triangles, confidence=valid, tracking_source='DOT published correspondences')
print(json.dumps({'corners': request.corners, 'frames': len(vertices), 'triangles': len(triangles), 'tracking_model': 'DOT published correspondences'}))
