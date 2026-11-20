import argparse
import io
import json
import zipfile
from pathlib import Path

import av
import cv2
import numpy as np


def audio_info(media):
    with av.open(media) as container:
        streams = list(container.streams.audio)
        if not streams:
            return []
        result = []
        for stream in streams:
            samples = 0
            energy = 0.0
            values = 0
            peak = 0.0
            first = None
            last = None
            frames = 0
            rates = set()
            channels = set()
            layouts = set()
            for frame in container.decode(stream):
                if frame.pts is None:
                    raise ValueError('An audio frame has no timestamp')
                timestamp = float(frame.pts * frame.time_base)
                if last is not None and timestamp < last - 0.05:
                    raise ValueError('Audio timestamps overlap by more than 50 ms')
                first = timestamp if first is None else first
                last = timestamp + frame.samples / frame.sample_rate
                data = frame.to_ndarray()
                numeric = data.astype(np.float64)
                if np.issubdtype(data.dtype, np.integer):
                    info = np.iinfo(data.dtype)
                    if info.min == 0:
                        numeric -= (info.max + 1) / 2
                    numeric /= max(abs(info.min), info.max + 1) if info.min < 0 else (info.max + 1) / 2
                if not np.isfinite(numeric).all():
                    raise ValueError('Audio contains non-finite samples')
                energy += float(np.sum(numeric * numeric))
                values += numeric.size
                peak = max(peak, float(np.abs(numeric).max()))
                samples += frame.samples
                frames += 1
                rates.add(frame.sample_rate)
                channels.add(len(frame.layout.channels))
                layouts.add(frame.layout.name)
            if not frames:
                raise ValueError('An audio stream contains no decodable frames')
            result.append({'codec': stream.codec_context.name, 'decoded_frames': frames, 'samples_per_channel': samples,
                           'sample_rates': sorted(rates), 'channels': sorted(channels), 'layouts': sorted(layouts),
                           'first_timestamp': first, 'end_timestamp': last, 'duration': last - first,
                           'normalized_rms': (energy / values) ** .5, 'normalized_peak': peak})
            if len(streams) > 1:
                raise ValueError('This export check requires a single audio stream')
        return result


def calibration_info(video_path, calibration, video_start):
    rate = calibration['sample_rate']
    pieces = []
    with av.open(str(video_path)) as container:
        if len(container.streams.audio) != 1 or len(container.streams.audio[0].layout.channels) != 2:
            raise ValueError('Stereo calibration requires exactly one stereo audio stream')
        resampler = av.AudioResampler(format='fltp', layout='stereo', rate=rate)
        for frame in container.decode(audio=0):
            for converted in resampler.resample(frame):
                pieces.append((float(converted.pts * converted.time_base) - video_start, converted.to_ndarray()))
        for converted in resampler.resample(None):
            pieces.append((float(converted.pts * converted.time_base) - video_start, converted.to_ndarray()))
    end = max(start + data.shape[1] / rate for start, data in pieces)
    samples = np.zeros((2, int(np.ceil(end * rate))), dtype=np.float64)
    for start, data in pieces:
        offset = round(start * rate)
        trim = max(0, -offset)
        samples[:, max(0, offset):offset + data.shape[1]] = data[:, trim:]
    result = []
    failures = []
    for signal in calibration['signals']:
        channel = signal['channel']
        start, stop = signal['start_seconds'], signal['end_seconds']
        segment = samples[channel, round((start + .2) * rate):round((stop - .2) * rate)]
        spectrum = np.abs(np.fft.rfft(segment * np.hanning(len(segment))))
        frequency = float(np.fft.rfftfreq(len(segment), 1 / rate)[np.argmax(spectrum)])
        window = round(.05 * rate)
        energy = np.asarray([np.sqrt(np.mean(samples[channel, offset:offset + window] ** 2)) for offset in range(0, samples.shape[1] - window + 1, window)])
        active = np.flatnonzero(energy > signal['amplitude'] * .15)
        onset = float(active[0] * .05) if len(active) else None
        ending = float((active[-1] + 1) * .05) if len(active) else None
        own = float(np.sqrt(np.mean(segment ** 2)))
        other = float(np.sqrt(np.mean(samples[1 - channel, round((start + .2) * rate):round((stop - .2) * rate)] ** 2)))
        separation = float(20 * np.log10(max(own, 1e-12) / max(other, 1e-12)))
        passed = abs(frequency - signal['frequency_hz']) <= 15 and onset is not None and abs(onset - start) <= .15 and abs(ending - stop) <= .15 and separation >= 20
        result.append({'channel': channel, 'expected_frequency_hz': signal['frequency_hz'], 'measured_frequency_hz': frequency,
                       'energy_onset_seconds': onset, 'energy_end_seconds': ending, 'rms': own, 'other_channel_rms': other,
                       'channel_separation_db': separation, 'passed': passed})
        if not passed:
            failures.append(f'Calibration signal on channel {channel} failed frequency, timing or separation checks')
    return result, failures


def design_info(video_path, expected_path, manifest):
    if not zipfile.is_zipfile(expected_path):
        raise ValueError('Design verification requires the source template ZIP')
    targets = [manifest['frame_count'] // 4, manifest['frame_count'] // 2, 3 * manifest['frame_count'] // 4]
    with zipfile.ZipFile(expected_path) as archive:
        surface = json.loads(archive.read(manifest['surface']))
        with av.open(io.BytesIO(archive.read(manifest['source']))) as source:
            reference = {index: frame.to_ndarray(format='rgb24') for index, frame in enumerate(source.decode(video=0)) if index in targets}
        masks = {}
        if manifest.get('occlusion'):
            with av.open(io.BytesIO(archive.read(manifest['occlusion']))) as source:
                masks = {index: frame.to_ndarray(format='rgb24')[:, :, 0] for index, frame in enumerate(source.decode(video=0)) if index in targets}
    selected = {}
    first = None
    with av.open(str(video_path)) as container:
        for frame in container.decode(video=0):
            timestamp = float(frame.pts * frame.time_base)
            first = timestamp if first is None else first
            relative = timestamp - first
            for target in targets:
                distance = abs(relative - target / manifest['fps'])
                if target not in selected or distance < selected[target][0]:
                    selected[target] = (distance, frame.to_ndarray(format='rgb24'))
    results = []
    for target in targets:
        region = np.zeros((manifest['height'], manifest['width']), dtype=np.uint8)
        points = np.asarray(surface['vertices'][target])
        for triangle in surface['triangles']:
            cv2.fillConvexPoly(region, np.rint(points[triangle]).astype(np.int32), 1)
        outside = region == 0
        eligible = region.astype(bool)
        if target in masks:
            eligible &= masks[target] < 64
        difference = np.max(np.abs(selected[target][1].astype(np.int16) - reference[target].astype(np.int16)), axis=2)
        baseline = float(np.percentile(difference[outside], 99.9)) if outside.any() else 0
        threshold = max(45, baseline + 10)
        changed = int(np.sum(difference[eligible] > threshold))
        count = int(eligible.sum())
        passed = selected[target][0] <= 1 / manifest['fps'] and changed >= max(500, .01 * count)
        results.append({'source_frame': target, 'timestamp_distance_seconds': selected[target][0], 'eligible_surface_pixels': count,
                        'outside_difference_p999': baseline, 'difference_threshold': threshold, 'changed_surface_pixels': changed,
                        'surface_mean_difference': float(difference[eligible].mean()) if count else None, 'passed': passed})
    return results, ([] if all(item['passed'] for item in results) else ['Design pixel changes were not established at all three sampled times'])


def check_export(video_path, expected_path, output_path, calibration_path=None, require_design=False):
    expected_audio = None
    if zipfile.is_zipfile(expected_path):
        with zipfile.ZipFile(expected_path) as archive:
            manifest = json.loads(archive.read('manifest.json'))
            expected_audio = audio_info(io.BytesIO(archive.read(manifest['source'])))
    else:
        manifest = json.loads(expected_path.read_text(encoding='utf-8'))
    expected_duration = manifest['frame_count'] / manifest['fps']
    tolerance = max(.5, 3 / manifest['fps'])
    times = []
    durations = []
    time_bases = []
    with av.open(str(video_path)) as container:
        if len(container.streams.video) != 1:
            raise ValueError('Expected exactly one exported video stream')
        stream = container.streams.video[0]
        codec = stream.codec_context.name
        for index, frame in enumerate(container.decode(stream)):
            if (frame.width, frame.height) != (manifest['width'], manifest['height']):
                raise ValueError(f'Video frame {index} dimensions do not match the manifest')
            if frame.pts is None:
                raise ValueError(f'Video frame {index} has no timestamp')
            timestamp = float(frame.pts * frame.time_base)
            if times and timestamp <= times[-1]:
                raise ValueError(f'Video frame {index} timestamp is not strictly increasing')
            times.append(timestamp)
            time_bases.append(float(frame.time_base))
            durations.append(float(frame.duration * frame.time_base) if frame.duration else 0)
    if len(times) < 2:
        raise ValueError('Export contains fewer than two decodable video frames')
    intervals = np.diff(times)
    duration = times[-1] - times[0] + (durations[-1] or float(np.median(intervals)))
    audio = audio_info(str(video_path))
    issues = []
    timestamp_tolerance = max(.001, max(time_bases) / 2 + 1e-9)
    timestamp_errors = np.abs(np.asarray(times) - np.arange(len(times)) / manifest['fps'])
    if len(times) != manifest['frame_count']:
        issues.append('Decoded video frame count differs from the manifest')
    if float(timestamp_errors.max()) > timestamp_tolerance:
        issues.append('Video frame timestamps differ from index/fps beyond the encoding time-base tolerance')
    if abs(duration - expected_duration) > tolerance:
        issues.append('Video duration differs from the manifest beyond tolerance')
    if float(intervals.max()) > tolerance:
        issues.append('Video contains a timestamp gap beyond tolerance')
    if expected_audio and not audio:
        issues.append('Source audio stream is missing from the export')
    for index, track in enumerate(audio):
        if index < len(expected_audio):
            reference_audio = expected_audio[index]
            if abs(track['first_timestamp'] - reference_audio['first_timestamp']) > .025:
                issues.append('Exported audio start differs from source audio by more than 25 ms')
            if abs(track['end_timestamp'] - reference_audio['end_timestamp']) > .025:
                issues.append('Exported audio end differs from source audio by more than 25 ms')
            if track['sample_rates'] != reference_audio['sample_rates'] or track['channels'] != reference_audio['channels']:
                issues.append('Exported audio sample rate or channel count differs from source audio')
    if expected_audio and audio and expected_audio[0]['normalized_rms'] > 1e-5 and audio[0]['normalized_rms'] <= 1e-5:
        issues.append('The source has measurable audio but exported audio is effectively silent')
    # 逐帧导出必须保留全部帧和规定时间轴；音频另行检查校准信号。
    report = {'video': str(video_path), 'expected': str(expected_path), 'codec': codec,
              'decoded_frames': len(times), 'expected_frames': manifest['frame_count'],
              'frame_count_difference': len(times) - manifest['frame_count'],
              'width': manifest['width'], 'height': manifest['height'],
              'first_timestamp': times[0], 'last_timestamp': times[-1],
              'maximum_frame_timestamp_error_seconds': float(timestamp_errors.max()),
              'timestamp_tolerance_seconds': timestamp_tolerance,
              'duration': duration, 'expected_duration': expected_duration,
              'interval_min': float(intervals.min()), 'interval_max': float(intervals.max()),
              'interval_median': float(np.median(intervals)), 'duration_tolerance_seconds': tolerance,
              'audio': audio, 'source_audio': expected_audio, 'issues': issues,
              'limits': 'Numerical decoding and timing checks only; audio RMS does not establish signal identity, and no visual quality is evaluated.'}
    if calibration_path:
        report['audio_calibration'], failures = calibration_info(video_path, json.loads(calibration_path.read_text(encoding='utf-8')), times[0])
        issues.extend(failures)
    if require_design:
        report['design_pixel_checks'], failures = design_info(video_path, expected_path, manifest)
        issues.extend(failures)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))
    if issues:
        raise ValueError('; '.join(issues))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('video', type=Path)
    parser.add_argument('expected', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--calibration', type=Path)
    parser.add_argument('--require-design', action='store_true')
    arguments = parser.parse_args()
    check_export(arguments.video, arguments.expected, arguments.output, arguments.calibration, arguments.require_design)
