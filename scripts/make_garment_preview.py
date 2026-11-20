import argparse
import io
import json
from pathlib import Path
from zipfile import ZipFile

import av
from PIL import Image, ImageDraw, ImageFont

parser = argparse.ArgumentParser()
parser.add_argument('project', type=Path)
parser.add_argument('video', type=Path)
parser.add_argument('output', type=Path)
args = parser.parse_args()
with ZipFile(args.project) as archive:
    manifest = json.loads(archive.read('manifest.json'))
    with av.open(io.BytesIO(archive.read(manifest['source']))) as container:
        originals = [frame.to_image() for frame in container.decode(video=0)]
with av.open(str(args.video)) as container:
    exports = [frame.to_image() for frame in container.decode(video=0)]
if len(originals) != manifest['frame_count'] or len(exports) != len(originals):
    raise ValueError('Preview requires every original and exported frame.')
font = ImageFont.load_default(size=17)
small = ImageFont.load_default(size=12)
frames = []
# 两侧使用相同局部范围和原始帧顺序，保留手指遮挡过程。
for original, export in zip(originals, exports, strict=True):
    picture = Image.new('RGB', (840, 390), '#171b15')
    draw = ImageDraw.Draw(picture)
    draw.text((14, 9), 'ORIGINAL FOOTAGE', font=font, fill='#d3d9c7')
    draw.text((434, 9), 'EDITABLE SURFACE MARKER', font=font, fill='#f7aa49')
    picture.paste(original.crop((70, 60, 390, 300)).resize((420, 315)), (0, 37))
    picture.paste(export.crop((70, 60, 390, 300)).resize((420, 315)), (420, 37))
    draw.text((14, 363), 'Footage: Cooper Hewitt / CC BY 3.0   |   Detail crop at original speed', font=small, fill='#bbc5af')
    frames.append(picture)
durations = [round((index + 1) * 1000 / manifest['fps']) - round(index * 1000 / manifest['fps']) for index in range(len(frames))]
args.output.parent.mkdir(parents=True, exist_ok=True)
frames[0].save(args.output, save_all=True, append_images=frames[1:], duration=durations,
               loop=0, format='WEBP', quality=75, method=6)
with Image.open(args.output) as image:
    if image.n_frames != len(frames) or image.size != (840, 390):
        raise ValueError('Animated preview did not retain its frame count or dimensions.')
    for index in range(image.n_frames):
        image.seek(index)
        image.load()
        if image.info['duration'] != durations[index] or image.info['timestamp'] != sum(durations[:index]):
            raise ValueError('Animated preview changed the original frame timing.')
print(json.dumps(dict(output=str(args.output), frames=len(frames), duration_ms=sum(durations),
                      bytes=args.output.stat().st_size, crop=[70, 60, 390, 300])))
