import argparse
import io
import json
from fractions import Fraction
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

import av
import numpy as np


parser = argparse.ArgumentParser(description='Create explicitly synthetic stereo timing calibration over real project video.')
parser.add_argument('project', type=Path)
parser.add_argument('output', type=Path)
parser.add_argument('mode', choices=['zero-aac', 'offset-aac', 'opus'])
args = parser.parse_args()
with ZipFile(args.project) as archive:
    files = {name: archive.read(name) for name in archive.namelist()}
manifest = json.loads(files['manifest.json'])
source_bytes = files[manifest['source']]
rate = 48000
fps = Fraction(str(manifest['fps']))
duration = manifest['frame_count'] / float(fps)
offset = .75 if args.mode == 'offset-aac' else 0
shift = 0 if args.mode == 'zero-aac' else .5
signals = [dict(channel=0, frequency_hz=440, start_seconds=1 + shift, end_seconds=2 + shift, amplitude=.25),
           dict(channel=1, frequency_hz=880, start_seconds=3 + shift, end_seconds=4 + shift, amplitude=.2)]
if duration < signals[-1]['end_seconds'] + .2:
    raise ValueError('The input video must cover both calibration signals and their trailing silence.')
args.output.mkdir(parents=True, exist_ok=True)
source_path = args.output / f'{args.mode}-source.{"webm" if args.mode == "opus" else "mp4"}'
project_path = args.output / f'{args.mode}.clingframe'
calibration_path = args.output / f'{args.mode}.json'
if any(path.exists() for path in [source_path, project_path, calibration_path]):
    raise FileExistsError('Use an output directory without existing files for this calibration mode.')
samples = np.zeros((2, round((duration - offset) * rate)), dtype=np.float32)
for signal in signals:
    start, end = [round((signal[key] - offset) * rate) for key in ['start_seconds', 'end_seconds']]
    samples[signal['channel'], start:end] = signal['amplitude'] * np.sin(2 * np.pi * signal['frequency_hz'] * np.arange(end - start) / rate)
with av.open(io.BytesIO(source_bytes)) as source, av.open(str(source_path), 'w') as output:
    if len(source.streams.video) != 1:
        raise ValueError('The source must contain exactly one video stream.')
    if args.mode == 'opus':
        video = output.add_stream('libvpx-vp9', rate=fps)
        video.width, video.height = manifest['width'], manifest['height']
        video.pix_fmt = 'yuv420p'
        video.options = {'lossless': '1', 'deadline': 'good', 'cpu-used': '4'}
    else:
        video = output.add_stream_from_template(source.streams.video[0])
    audio = output.add_stream('libopus' if args.mode == 'opus' else 'aac', rate=rate)
    audio.layout = 'stereo'
    audio.bit_rate = 192000
    packets = []
    # AAC 复用原视频包；Opus 容器使用无损 VP9，并检查全部解码像素。
    if args.mode == 'opus':
        for index, frame in enumerate(source.decode(video=0)):
            if frame.pts is None or abs(float(frame.pts * frame.time_base) - index / float(fps)) > .001:
                raise ValueError('Source timestamps do not match the project timeline.')
            frame.pts, frame.time_base = index, 1 / fps
            packets.extend(video.encode(frame))
        packets.extend(video.encode())
    else:
        for packet in source.demux(video=0):
            if packet.dts is not None:
                packet.stream = video
                packets.append(packet)
    block_size = 1024 if args.mode == 'zero-aac' else 960
    for position in range(0, samples.shape[1], block_size):
        frame = av.AudioFrame.from_ndarray(np.ascontiguousarray(samples[:, position:position + block_size]), format='fltp', layout='stereo')
        frame.sample_rate, frame.time_base = rate, Fraction(1, rate)
        frame.pts = position + round(offset * rate)
        packets.extend(audio.encode(frame))
    packets.extend(audio.encode())
    for packet in sorted(packets, key=lambda item: float(item.dts * item.time_base)):
        output.mux(packet)
with av.open(str(source_path)) as container:
    decoded = list(container.decode(video=0))
with av.open(io.BytesIO(source_bytes)) as container:
    reference = list(container.decode(video=0))
if len(decoded) != manifest['frame_count'] or len(decoded) != len(reference):
    raise ValueError('Calibration video frame count differs from the input project.')
for index, (actual, expected) in enumerate(zip(decoded, reference, strict=True)):
    if not np.array_equal(actual.to_ndarray(), expected.to_ndarray()):
        raise ValueError(f'Calibration changed source video pixels at frame {index}.')
    if actual.pts is None or abs(float(actual.pts * actual.time_base) - index / float(fps)) > .001:
        raise ValueError(f'Calibration changed the video timeline at frame {index}.')
calibration = dict(sample_rate=rate, channels=2, signals=signals, intended_audio_start_seconds=offset,
                   notes='Synthetic mathematical stereo audio calibration over the supplied real video. Only timing, frequency and channel checks; no music or speech quality claim.')
del files[manifest['source']]
manifest.update(source=source_path.name, name=f'Synthetic {args.mode} audio calibration', audio_calibration=calibration,
                notes=calibration['notes'])
files[source_path.name] = source_path.read_bytes()
files['manifest.json'] = json.dumps(manifest).encode()
files['audio-calibration.json'] = json.dumps(calibration).encode()
with ZipFile(project_path, 'w', ZIP_DEFLATED) as archive:
    for name, data in files.items():
        archive.writestr(name, data)
calibration_path.write_text(json.dumps(calibration, indent=2), encoding='utf-8')
print(json.dumps({'project': str(project_path), 'calibration': str(calibration_path), 'identical_video_frames': len(decoded)}, indent=2))
