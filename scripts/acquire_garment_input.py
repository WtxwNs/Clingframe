import argparse
import json
from pathlib import Path

import av
import numpy as np
import requests


parser = argparse.ArgumentParser()
parser.add_argument('--proxy')
parser.add_argument('--source', type=Path, help='Official downloaded video with its adjacent yt-dlp .info.json file')
args = parser.parse_args()
root = Path('.cache/inputs')
root.mkdir(parents=True, exist_ok=True)
name = 'cooper-hewitt-folding-miyake-dress'
source = args.source if args.source else root / f'{name}.webm'
url = 'https://upload.wikimedia.org/wikipedia/commons/a/a4/Collections_in_Motion-_Folding_Miyake_Dress.webm'
provenance = {
    'title': 'Collections in Motion: Folding Miyake Dress', 'author': 'Cooper Hewitt',
    'license': 'CC BY 3.0', 'license_url': 'https://creativecommons.org/licenses/by/3.0/',
    'source_url': url,
    'description_url': 'https://commons.wikimedia.org/wiki/File:Collections_in_Motion-_Folding_Miyake_Dress.webm',
    'original_publication': 'https://www.youtube.com/watch?v=Sw2gyvEQkQU',
    'institution_description': 'https://www.cooperhewitt.org/2016/09/22/three-dimensions-of-plastic-upcycling/',
    'object_description': 'Textile conservator Kira Eng-Wilmot unfolds and refolds an Issey Miyake and Reality Lab garment with permanent folds.',
    'license_review': 'Commons records review of the original Creative Commons license on 20 July 2016.',
    'scope': 'Real garment-handling input; no surface placement or tracking quality has been verified.',
}
if args.source:
    if not source.is_file():
        raise FileNotFoundError(source)
    source_metadata = json.loads(source.with_suffix('.info.json').read_text(encoding='utf-8'))
    if source_metadata['id'] != 'Sw2gyvEQkQU' or source_metadata['uploader'] != 'Cooper Hewitt':
        raise ValueError('The supplied metadata does not identify the official Cooper Hewitt video.')
    if 'Creative Commons Attribution' not in source_metadata['license']:
        raise ValueError('The supplied source metadata does not declare the required reuse license.')
    provenance['source_url'] = provenance['original_publication']
    provenance['acquisition'] = {
        'tool': 'yt-dlp', 'source_format': source_metadata['format_id'],
        'declared_dimensions': [source_metadata['width'], source_metadata['height']],
        'declared_license': source_metadata['license'],
    }
if not source.exists():
    # 单次有界请求；限流时记录 Retry-After 并退出，避免自动反复请求。
    proxies = {'http': args.proxy, 'https': args.proxy} if args.proxy else None
    with requests.get(url, stream=True, timeout=(15, 60), proxies=proxies,
                      headers={'User-Agent': 'Clingframe-input-acquisition/0.1 (licensed research sample)'}) as response:
        if response.status_code == 429:
            (root / f'{name}.download-status.json').write_text(json.dumps({
                'status': 429, 'retry_after': response.headers.get('Retry-After'), 'url': url,
            }, indent=2), encoding='utf-8')
        response.raise_for_status()
        partial = source.with_suffix('.partial')
        total = 0
        with partial.open('wb') as target:
            for block in response.iter_content(1024 * 1024):
                total += len(block)
                if total > 25 * 1024 * 1024:
                    raise ValueError('Official source exceeds the 25 MiB acquisition limit')
                target.write(block)
        partial.replace(source)

selected = []
timestamps = []
frame_indices = []
with av.open(str(source)) as container:
    stream = container.streams.video[0]
    rate = stream.average_rate
    if rate is None:
        raise ValueError('The source has no declared frame rate')
    source_dimensions = [stream.width, stream.height]
    for index, frame in enumerate(container.decode(video=0)):
        if frame.pts is None:
            raise ValueError(f'Source frame {index} has no timestamp')
        timestamp = float(frame.pts * frame.time_base)
        timestamps.append(timestamp)
        if 10 <= timestamp < 14:
            selected.append(frame.reformat(width=960, height=540, format='rgb24').to_ndarray())
            frame_indices.append(index)
if len(selected) < 2:
    raise ValueError('The source does not contain the requested continuous interval')
intervals = np.diff(timestamps)
if np.any(intervals <= 0) or np.max(np.abs(intervals - 1 / float(rate))) > .002:
    raise ValueError('Source timestamps do not match a constant-frame-rate timeline')
clip = root / f'{name}-10-14s.mp4'
with av.open(str(clip), 'w') as output:
    video = output.add_stream('libx264', rate=rate)
    video.width, video.height, video.pix_fmt = 960, 540, 'yuv420p'
    for pixels in selected:
        for packet in video.encode(av.VideoFrame.from_ndarray(pixels, format='rgb24')):
            output.mux(packet)
    for packet in video.encode():
        output.mux(packet)
with av.open(str(clip)) as output:
    decoded = list(output.decode(video=0))
if len(decoded) != len(selected):
    raise ValueError('Clip decoding did not preserve the selected frame count')
if any(frame.pts is None or abs(float(frame.pts * frame.time_base) - index / float(rate)) > .001
       for index, frame in enumerate(decoded)):
    raise ValueError('Clip timestamps do not preserve the original frame rate')
provenance.update({
    'source_bytes': source.stat().st_size, 'source_decoded_frames': len(timestamps),
    'source_dimensions': source_dimensions, 'fps_numerator': rate.numerator, 'fps_denominator': rate.denominator,
    'source_first_timestamp': timestamps[0], 'source_last_timestamp': timestamps[-1],
    'clip': str(clip), 'clip_frames': len(selected), 'clip_dimensions': [960, 540],
    'source_frame_indices': frame_indices, 'source_interval_seconds': [10, 14],
    'actual_first_source_timestamp': timestamps[frame_indices[0]], 'actual_last_source_timestamp': timestamps[frame_indices[-1]],
    'changes': 'Selected original consecutive frames in [10,14) seconds, resized to 960x540, encoded H.264 with original frame rate, omitted audio.',
    'numerical_mean_adjacent_rgb_difference': float(np.mean([np.abs(a.astype(np.int16)-b.astype(np.int16)).mean() for a,b in zip(selected[:-1], selected[1:], strict=True)])),
})
(root / f'{name}.provenance.json').write_text(json.dumps(provenance, indent=2), encoding='utf-8')
print(json.dumps({key:value for key,value in provenance.items() if key != 'source_frame_indices'}, indent=2))
