import argparse
from pathlib import Path

import av
from PIL import Image


parser = argparse.ArgumentParser()
parser.add_argument('recording', type=Path)
parser.add_argument('output', type=Path)
args = parser.parse_args()
if args.output.exists():
    raise FileExistsError('Choose a new preview output path.')
if args.output.suffix.lower() != '.webp':
    raise ValueError('The preview output must use the .webp extension.')

start, end, fps = 12.0, 20.0, 10
frames = []
next_time = start
with av.open(str(args.recording)) as container:
    for frame in container.decode(video=0):
        if frame.time is None:
            raise ValueError('The recording must have frame timestamps.')
        if frame.time >= end:
            break
        if frame.time + 1e-6 >= next_time:
            picture = frame.to_image()
            picture = picture.resize((960, round(picture.height * 960 / picture.width)), Image.Resampling.LANCZOS)
            frames.append(picture)
            next_time += 1 / fps
if len(frames) != round((end - start) * fps):
    raise ValueError('The recording does not cover the complete preview interval.')

# 使用 Pillow 动画 WebP 编码，保持原录制顺序及每帧 100 毫秒的播放时间。
args.output.parent.mkdir(parents=True, exist_ok=True)
frames[0].save(args.output, format='WEBP', save_all=True, append_images=frames[1:],
               duration=100, loop=0, lossless=False, quality=70, method=6,
               minimize_size=True)
with Image.open(args.output) as result:
    duration = 0
    if result.n_frames != len(frames) or result.size != frames[0].size:
        raise ValueError('Preview frame count or dimensions differ from the sampled recording.')
    for index in range(result.n_frames):
        result.seek(index)
        result.load()
        if result.info['timestamp'] != index * 100 or result.info['duration'] != 100:
            raise ValueError('Preview frame timestamp differs from the sampled recording.')
        duration += result.info['duration']
    if duration != 8000:
        raise ValueError('Preview timing differs from the original interval.')
    print({'frames': result.n_frames, 'duration_ms': duration, 'size': result.size, 'bytes': args.output.stat().st_size})
