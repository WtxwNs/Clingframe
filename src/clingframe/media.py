from dataclasses import dataclass
from fractions import Fraction
from math import ceil
from pathlib import Path

import av
import numpy as np


@dataclass(frozen=True)
class Video:
    frames: np.ndarray
    fps: Fraction


def read_video(
    path: Path,
    limit: int | None = None,
    *,
    max_decoded_bytes: int | None = None,
    max_duration_seconds: float | None = None,
) -> Video:
    if limit is not None and (not isinstance(limit, int) or limit < 2):
        raise ValueError("The video frame limit must be an integer of at least two.")
    if max_decoded_bytes is not None and (not isinstance(max_decoded_bytes, int) or max_decoded_bytes < 1):
        raise ValueError("The decoded-video byte limit must be a positive integer.")
    if max_duration_seconds is not None and (not np.isfinite(max_duration_seconds) or max_duration_seconds <= 0):
        raise ValueError("The decoded-video duration limit must be a positive finite number.")
    with av.open(str(path)) as container:
        if not container.streams.video:
            raise ValueError("The input file contains no video stream.")
        stream = container.streams.video[0]
        if stream.average_rate is None or stream.average_rate <= 0:
            raise ValueError("The input video has no readable frame rate.")
        fps = Fraction(stream.average_rate.numerator, stream.average_rate.denominator)
        frames = []
        timestamps = []
        dimensions: tuple[int, int] | None = None
        decoded_bytes = 0
        for frame in container.decode(stream):
            if dimensions is None:
                dimensions = (frame.width, frame.height)
            elif dimensions != (frame.width, frame.height):
                raise ValueError("The video dimensions change between frames. Convert the input to a fixed resolution before tracking.")
            frame_bytes = frame.width * frame.height * 3
            if max_decoded_bytes is not None and decoded_bytes + frame_bytes > max_decoded_bytes:
                raise ValueError(f"Decoded video exceeds {max_decoded_bytes / 1024**2:g} MB. Use a shorter shot or reduce its resolution.")
            if max_duration_seconds is not None:
                if frame.time is None:
                    raise ValueError("Video timestamps are missing. Convert to constant frame rate first.")
                origin = timestamps[0] if timestamps else frame.time
                if frame.time - origin + 1 / float(fps) > max_duration_seconds + 1e-9:
                    raise ValueError(f"Decoded video exceeds {max_duration_seconds:g} seconds. Trim the source before importing it.")
            frames.append(frame.to_ndarray(format="rgb24"))
            timestamps.append(frame.time)
            decoded_bytes += frame_bytes
            if limit is not None and len(frames) >= limit:
                break
    if len(frames) < 2:
        raise ValueError("A video must contain at least two decoded frames.")
    if any(t is None for t in timestamps):
        raise ValueError("Video timestamps are missing. Convert to constant frame rate first.")
    elapsed = np.asarray(timestamps) - timestamps[0]
    expected = np.arange(len(timestamps)) / float(fps)
    if not np.allclose(elapsed, expected, atol=0.002, rtol=0):
        raise ValueError("Variable frame rate input: convert to constant frame rate before tracking.")
    return Video(np.stack(frames), fps)


def _source_audio(path: Path, duration: Fraction) -> tuple[np.ndarray, str] | None:
    sample_rate = 48000
    with av.open(str(path)) as container:
        if not container.streams.video:
            raise ValueError("The audio source must be a video containing the frames being exported.")
        if len(container.streams.audio) > 1:
            raise ValueError("The source contains multiple audio tracks. Select one track before importing the video.")
        if not container.streams.audio:
            return None
        first_video = next(container.decode(container.streams.video[0]), None)
        if first_video is None or first_video.pts is None or first_video.time_base is None:
            raise ValueError("The source video needs a timestamped first frame to synchronize its audio.")
        origin = first_video.pts * Fraction(first_video.time_base.numerator, first_video.time_base.denominator)

    # 保持源音轨相对首个视频帧的偏移；缺少音频的时间区间保持静音。
    output: np.ndarray | None = None
    layout = ""
    resampler: av.AudioResampler | None = None
    copied_samples = 0
    previous_end: int | None = None
    timestamp_tolerance = 1
    sample_count = ceil(duration * sample_rate)

    def copy_frame(frame: av.AudioFrame) -> None:
        nonlocal copied_samples, previous_end
        if frame.pts is None or frame.time_base is None:
            raise ValueError("The source audio contains missing timestamps and cannot be synchronized.")
        samples = frame.to_ndarray()
        if not np.isfinite(samples).all():
            raise ValueError("The source audio contains non-finite samples.")
        timestamp = frame.pts * Fraction(frame.time_base.numerator, frame.time_base.denominator)
        start = round((timestamp - origin) * sample_rate)
        # 容器时间戳可能只有毫秒精度；该精度以内的取整误差保持样本连续。
        if previous_end is not None and abs(start - previous_end) <= timestamp_tolerance:
            start = previous_end
        end = start + frame.samples
        if previous_end is not None and start < previous_end:
            raise ValueError("The source audio timestamps overlap or move backwards. Repair the source audio before importing it.")
        previous_end = end
        left, right = max(0, start), min(sample_count, end)
        if right > left:
            output[:, left:right] = samples[:, left - start:right - start]
            copied_samples += right - left

    with av.open(str(path)) as container:
        stream = container.streams.audio[0]
        for frame in container.decode(stream):
            if frame.pts is None or frame.time_base is None:
                raise ValueError("The source audio contains missing timestamps and cannot be synchronized.")
            timestamp_tolerance = max(1, ceil(Fraction(frame.time_base.numerator, frame.time_base.denominator) * sample_rate))
            channels = len(frame.layout.channels)
            if channels not in {1, 2}:
                raise ValueError("Audio export supports mono and stereo. Convert surround audio to an explicitly chosen mono or stereo mix before importing.")
            current_layout = "mono" if channels == 1 else "stereo"
            if resampler is None:
                layout = current_layout
                output = np.zeros((channels, sample_count), dtype=np.float32)
                resampler = av.AudioResampler(format="fltp", layout=layout, rate=sample_rate)
            elif layout != current_layout:
                raise ValueError("The audio channel layout changes within the source video.")
            timestamp = frame.pts * Fraction(frame.time_base.numerator, frame.time_base.denominator)
            if timestamp >= origin + duration:
                break
            for converted in resampler.resample(frame):
                copy_frame(converted)
        if resampler is None:
            raise ValueError("The source declares an audio track but contains no decodable audio frames.")
        for converted in resampler.resample(None):
            copy_frame(converted)
    return (output, layout) if copied_samples else None


def write_video(path: Path, frames: np.ndarray, fps: Fraction, *, audio_source: Path | None = None) -> bool:
    frames = np.asarray(frames)
    if frames.dtype != np.uint8 or frames.ndim != 4 or frames.shape[-1] != 3 or min(frames.shape[:3]) < 1:
        raise ValueError("Expected nonempty uint8 RGB video frames [T,H,W,3].")
    if frames.shape[1] % 2 or frames.shape[2] % 2:
        raise ValueError("H.264 yuv420p export requires even video width and height.")
    if not isinstance(fps, (Fraction, int)) or fps <= 0:
        raise ValueError("The output frame rate must be a positive Fraction or integer.")
    fps = Fraction(fps)
    path = Path(path)
    if path.suffix.lower() != ".mp4":
        raise ValueError("Video export uses H.264/AAC in an .mp4 container.")
    if audio_source is not None and path.resolve() == Path(audio_source).resolve():
        raise ValueError("Choose an output path different from the source video.")
    audio = _source_audio(Path(audio_source), Fraction(len(frames), 1) / fps) if audio_source is not None else None
    path.parent.mkdir(parents=True, exist_ok=True)
    with av.open(str(path), "w", options={"movflags": "+faststart"}) as container:
        stream = container.add_stream("libx264", rate=fps)
        stream.width = frames.shape[2]
        stream.height = frames.shape[1]
        stream.pix_fmt = "yuv420p"
        stream.options = {"crf": "18", "preset": "medium"}
        audio_stream = None
        if audio is not None:
            audio_stream = container.add_stream("aac", rate=48000)
            audio_stream.layout = audio[1]
            audio_stream.bit_rate = 192000 if audio[1] == "stereo" else 96000
        audio_cursor = 0
        for index, rgb in enumerate(frames):
            frame = av.VideoFrame.from_ndarray(rgb, format="rgb24")
            frame.pts = index
            frame.time_base = 1 / fps
            for packet in stream.encode(frame):
                container.mux(packet)
            if audio_stream is not None:
                # 按视频时间推进音频编码，避免长视频产生大量待交织的数据包。
                boundary = min(audio[0].shape[1], ceil(Fraction(index + 1, 1) / fps * 48000))
                while audio_cursor < boundary:
                    end = min(audio[0].shape[1], audio_cursor + 1024)
                    audio_frame = av.AudioFrame.from_ndarray(np.ascontiguousarray(audio[0][:, audio_cursor:end]), format="fltp", layout=audio[1])
                    audio_frame.sample_rate = 48000
                    audio_frame.time_base = Fraction(1, 48000)
                    audio_frame.pts = audio_cursor
                    for packet in audio_stream.encode(audio_frame):
                        container.mux(packet)
                    audio_cursor = end
        for packet in stream.encode():
            container.mux(packet)
        if audio_stream is not None:
            for packet in audio_stream.encode():
                container.mux(packet)
    return audio is not None
