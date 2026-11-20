import argparse
import json
from pathlib import Path
from zipfile import ZipFile

import av
import cv2
import numpy as np
from scipy.interpolate import LinearNDInterpolator
from scipy.spatial import Delaunay


def require(condition, message):
    if not condition:
        raise ValueError(message)


def decode(path):
    with av.open(str(path)) as container:
        stream = container.streams.video[0]
        fps = float(stream.average_rate)
        frames = [frame.to_ndarray(format='rgb24') for frame in container.decode(stream)]
    require(len(frames) > 0, f'视频为空：{path}')
    return np.stack(frames), fps


def stats(values):
    array = np.asarray(values)
    require(array.size > 0 and np.isfinite(array).all(), '统计数据为空或包含无效数值')
    return {'mean': float(array.mean()), 'median': float(np.median(array)), 'p95': float(np.percentile(array, 95)), 'p99': float(np.percentile(array, 99)), 'max': float(array.max())}


def check(directory, annotation_path, noise_mean, noise_p99):
    annotation = json.loads(annotation_path.read_text(encoding='utf-8'))
    with ZipFile(directory / 'template.clingframe') as archive:
        manifest = json.loads(archive.read('manifest.json'))
        surface = json.loads(archive.read(manifest['surface']))
        for member in [manifest['source'], manifest.get('occlusion')]:
            if member is not None:
                require(archive.read(member) == (directory / member).read_bytes(), f'项目内外视频内容不同：{member}')
    require(manifest['tracking_model'] != 'DOT published correspondences', '必须检查实际模型输出目录')
    vertices = np.asarray(surface['vertices'], dtype=np.float64)
    triangles_raw = np.asarray(surface['triangles'])
    require(np.issubdtype(triangles_raw.dtype, np.integer), '三角形索引必须是整数')
    triangles = triangles_raw.astype(np.int64)
    confidence = np.asarray(surface['confidence'])
    with np.load(directory / 'tracks.npz', allow_pickle=False) as arrays:
        tracks = arrays['tracks'].copy()
        reference = arrays['reference'].copy()
        stored_triangles = arrays['triangles'].copy()
        stored_uv = arrays['uv'].copy()
        stored_confidence = arrays['confidence'].copy()
    require(vertices.shape == tracks.shape and vertices.ndim == 3 and vertices.shape[-1] == 2, '轨迹与项目顶点形状不一致')
    require(np.isfinite(vertices).all() and np.isfinite(tracks).all(), '轨迹含无效数值')
    require(confidence.shape == vertices.shape[:2] and np.isfinite(confidence).all() and np.all((confidence >= 0) & (confidence <= 1)), 'confidence 无效')
    require(np.array_equal(confidence, stored_confidence), '打包前后 confidence 不一致')
    require(np.array_equal(triangles, stored_triangles), '打包前后三角形不一致')
    require(np.allclose(np.asarray(surface['uv']), stored_uv), '打包前后 UV 不一致')
    require(triangles.ndim == 2 and triangles.shape[1] == 3 and len(triangles) > 0, '三角形数组无效')
    require(triangles.min() >= 0 and triangles.max() < vertices.shape[1], '三角形引用不存在的顶点')
    require(len(np.unique(np.sort(triangles, axis=1), axis=0)) == len(triangles), '存在重复三角形')
    require(len(np.unique(triangles)) == vertices.shape[1], '存在未使用的顶点')
    edges = np.concatenate([triangles[:, [0, 1]], triangles[:, [1, 2]], triangles[:, [2, 0]]])
    _, incidence = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
    require(np.all(incidence <= 2), '存在三个以上三角形共享同一边')
    a, b, c = (vertices[:, triangles[:, index]] for index in range(3))
    ab, ac = b-a, c-a
    areas = (ab[..., 0]*ac[..., 1] - ab[..., 1]*ac[..., 0])/2
    require(np.all(areas > 1e-8), '存在翻转或退化三角形')
    source, fps = decode(directory / manifest['source'])
    count, height, width, _ = source.shape
    require((count, height, width) == (manifest['frame_count'], manifest['height'], manifest['width']), '视频与 manifest 尺寸或帧数不一致')
    require(count == len(vertices) and abs(fps-manifest['fps']) < 1e-4, '视频时间轴与网格不一致')
    require((height, width) == tuple(annotation['size'][:2]) and count <= len(annotation['points_by_frame']), 'DOT 标注与视频形状不一致')
    reference_frame = manifest['reference_frame']
    require(0 <= reference_frame < count, '参考帧越界')
    movement = np.linalg.norm(vertices-vertices[reference_frame], axis=-1)
    require(float(movement.max()) > 1.0, '输出网格没有产生超过一个像素的实际运动')
    ground = np.asarray(annotation['points_by_frame'], dtype=np.float64)[:count]
    tessellation = Delaunay(ground[reference_frame])
    # 仅在已发布标注覆盖的凸包内部计算插值，边界外查询明确排除。
    displacements = np.stack([LinearNDInterpolator(tessellation, frame-ground[reference_frame])(reference) for frame in ground])
    expected = reference[None] + displacements
    valid = np.isfinite(expected).all(axis=-1)
    valid[reference_frame] = False
    require(valid.any(), '没有可评价的非参考帧查询点')
    report = {
        'directory': str(directory.resolve()), 'tracking_model': manifest['tracking_model'],
        'video': {'frames': count, 'width': width, 'height': height, 'fps': fps},
        'mesh': {'points': vertices.shape[1], 'triangles': len(triangles), 'minimum_area': float(areas.min()), 'movement_pixels': stats(movement)},
        'annotation_interpolation': {'method': 'SciPy LinearNDInterpolator on the published reference-point Delaunay triangulation; interpolate displacement', 'evaluated_pairs': int(valid.sum()), 'excluded_pairs': int(valid.size-valid.sum()), 'reference_frame_excluded': reference_frame, 'raw_track_error_pixels': stats(np.linalg.norm(tracks-expected, axis=-1)[valid]), 'mesh_error_pixels': stats(np.linalg.norm(vertices-expected, axis=-1)[valid]), 'scope': 'DOT annotation-grid interpolation error; includes interpolation/calibration error and is not direct ground truth at these query points.'},
        'occlusion': {'status': 'not supplied'}, 'design': {'status': 'not supplied'},
    }
    mesh_errors = np.linalg.norm(vertices-expected, axis=-1)
    locations = np.argwhere(valid)
    worst = locations[np.argsort(mesh_errors[valid])[-5:][::-1]]
    report['annotation_interpolation']['worst_mesh_samples'] = [
        {'frame': int(frame), 'query': int(query), 'error_pixels': float(mesh_errors[frame, query])}
        for frame, query in worst
    ]
    report['annotation_interpolation']['queries_inside_annotation_hull'] = int(valid.any(axis=0).sum())
    masks = None
    if manifest.get('occlusion'):
        masks, mask_fps = decode(directory / manifest['occlusion'])
        require(masks.shape == source.shape and abs(mask_fps-fps) < 1e-4, '遮挡视频尺寸、帧数或帧率不一致')
        report['occlusion'] = {'status': 'decoded', 'frames': len(masks), 'maximum_channel_spread': int(np.ptp(masks.astype(np.int16), axis=-1).max()), 'scope': 'No annotation mask was supplied; segmentation accuracy is not measured.'}
    if (directory / 'design.mp4').exists():
        design, design_fps = decode(directory / 'design.mp4')
        require(design.shape == source.shape and abs(design_fps-fps) < 1e-4, '设计视频尺寸、帧数或帧率不一致')
        difference = np.abs(design.astype(np.int16)-source.astype(np.int16)).mean(axis=-1)
        changed = int(np.count_nonzero(difference > 16))
        require(changed > 100, '设计视频缺少可确认的像素修改')
        report['design'] = {'status': 'decoded and changed', 'pixels_with_mean_difference_over_16': changed, 'difference': stats(difference)}
        if masks is not None:
            # 有损视频使用全通道 255 的内部区域，侵蚀边缘以减少编码扩散影响。
            protected = np.stack([cv2.erode(np.all(frame == 255, axis=-1).astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool) for frame in masks])
            require(np.count_nonzero(protected) > 100, '没有足够的严格 255 保护区域可检查')
            protected_stats = stats(difference[protected])
            report['occlusion']['protected_pixels'] = int(protected.sum())
            report['occlusion']['protected_rgb_mean_absolute_error'] = protected_stats
            report['occlusion']['encoding_noise_limits'] = {'mean': noise_mean, 'p99': noise_p99}
            require(protected_stats['mean'] <= noise_mean and protected_stats['p99'] <= noise_p99, f'保护区域差异超过编码噪声阈值：{protected_stats}')
    report['structural_checks'] = 'passed'
    return report


parser = argparse.ArgumentParser()
parser.add_argument('directory', type=Path)
parser.add_argument('annotations', type=Path)
parser.add_argument('--output', type=Path)
parser.add_argument('--encoding-noise-mean', type=float, default=3.0)
parser.add_argument('--encoding-noise-p99', type=float, default=12.0)
args = parser.parse_args()
require(args.encoding_noise_mean >= 0 and args.encoding_noise_p99 >= 0, '编码噪声阈值必须非负')
result = check(args.directory, args.annotations, args.encoding_noise_mean, args.encoding_noise_p99)
text = json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False)
if args.output:
    args.output.write_text(text, encoding='utf-8')
print(text)
