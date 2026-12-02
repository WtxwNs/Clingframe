from fractions import Fraction
from math import floor, isfinite
from pathlib import Path
import os
import subprocess

import av
from imageio_ffmpeg import get_ffmpeg_exe


def probe_video(path: Path) -> dict:
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Video file was not found: {path}")
    with av.open(str(path)) as container:
        if len(container.streams.video) != 1:
            raise ValueError("Choose a file containing exactly one video track.")
        if len(container.streams.audio) > 1:
            raise ValueError("Choose one audio track before importing this video.")
        stream = container.streams.video[0]
        if stream.average_rate is None or stream.average_rate <= 0:
            raise ValueError("The source has no readable average frame rate.")
        fps = Fraction(stream.average_rate)
        if not 0 < stream.width * stream.height <= 33_554_432:
            raise ValueError("Source video frames must contain at most 33 megapixels.")
        aspect = stream.sample_aspect_ratio
        if aspect is not None and aspect > 0 and aspect != 1:
            raise ValueError("Import a video with square pixels; convert this source's pixel aspect ratio first.")
        first = next(container.decode(stream), None)
        if first is None or first.pts is None or first.time_base is None:
            raise ValueError("The source needs a decodable first frame with a timestamp.")
        origin = first.pts * first.time_base
        if stream.duration is not None and stream.time_base is not None:
            duration = float(stream.duration * stream.time_base)
        else:
            # 部分容器的总时长包含非零起点或更长音轨；读取视频 packet 的真实末尾。
            last_time, last_duration = None, None
            with av.open(str(path)) as timeline:
                for packet in timeline.demux(video=0):
                    if not packet.size or packet.pts is None or packet.time_base is None:
                        continue
                    timestamp = packet.pts * packet.time_base
                    if last_time is None or timestamp > last_time:
                        last_time = timestamp
                        last_duration = packet.duration * packet.time_base
            if last_time is None or last_duration is None or last_duration <= 0:
                raise ValueError("The source has no readable video duration. Save it in a seekable MP4 container.")
            duration = float(last_time + last_duration - origin)
        if not isfinite(duration) or duration <= 0:
            raise ValueError("The source video duration must be positive and finite.")
        rotation = first.rotation
        if rotation % 90:
            raise ValueError("Source rotation must be a multiple of 90 degrees. Apply the rotation before importing.")
        width, height = first.width, first.height
        if rotation % 180:
            width, height = height, width
        channels = 0
        audio_start, audio_end = None, None
        if container.streams.audio:
            audio_stream = container.streams.audio[0]
            channels = len(audio_stream.codec_context.layout.channels)
            if channels not in (1, 2):
                raise ValueError("Import mono or stereo audio. Select a mix before importing surround audio.")
            if audio_stream.start_time is not None and audio_stream.time_base is not None:
                audio_start = float(audio_stream.start_time * audio_stream.time_base)
                if audio_stream.duration is not None:
                    audio_end = audio_start + float(audio_stream.duration * audio_stream.time_base)
        return {
            "width": width, "height": height, "duration_seconds": duration,
            "fps": float(fps), "fps_fraction": str(fps),
            "has_audio": bool(channels), "audio_channels": channels,
            "audio_start_seconds": audio_start, "audio_end_seconds": audio_end,
            "rotation_degrees": rotation,
            "video_origin_seconds": float(origin),
            "container_start_seconds": container.start_time / av.time_base if container.start_time is not None else 0.0,
        }


def transcode_clip(
    source: Path,
    output: Path,
    *,
    start_seconds: float,
    end_seconds: float,
    width: int,
    height: int,
    fps: Fraction,
    max_decoded_bytes: int,
    max_duration_seconds: float,
) -> dict:
    source, output = Path(source), Path(output)
    if output.exists() or output.resolve() == source.resolve():
        raise FileExistsError("Choose a new output path for the converted clip.")
    if output.suffix.lower() != ".mp4":
        raise ValueError("Converted clips use an .mp4 container.")
    if any(not isinstance(value, (float, int)) or isinstance(value, bool) or not isfinite(value) for value in (start_seconds, end_seconds, max_duration_seconds)):
        raise ValueError("Clip times and the duration limit must be finite numbers.")
    if max_duration_seconds <= 0 or not 0 <= start_seconds < end_seconds:
        raise ValueError("Choose a positive clip interval starting at or after zero.")
    if end_seconds - start_seconds > max_duration_seconds + 1e-9:
        raise ValueError(f"Choose a continuous clip of {max_duration_seconds:g} seconds or less.")
    if not isinstance(max_decoded_bytes, int) or isinstance(max_decoded_bytes, bool) or max_decoded_bytes <= 0:
        raise ValueError("The decoded-video limit must be a positive integer byte count.")
    if any(not isinstance(value, int) or isinstance(value, bool) or value < 2 or value % 2 for value in (width, height)):
        raise ValueError("Output width and height must be positive even integers of at least two pixels.")
    if not isinstance(fps, (int, Fraction)) or isinstance(fps, bool) or not 0 < fps <= 240:
        raise ValueError("Choose a constant output frame rate greater than zero and at most 240 fps.")
    fps = Fraction(fps)
    count = floor((end_seconds - start_seconds) * float(fps) + 1e-7)
    if count < 2:
        raise ValueError("Choose an interval containing at least two output frames.")
    if count * width * height * 3 > max_decoded_bytes:
        raise ValueError(f"This clip exceeds the {max_decoded_bytes / 1024**2:g} MB decoded-video limit. Shorten it or choose a smaller output size.")
    metadata = probe_video(source)
    if end_seconds > metadata["duration_seconds"] + 1e-6:
        raise ValueError("The selected interval extends beyond the source video's duration.")
    if width > metadata["width"] or height > metadata["height"]:
        raise ValueError("Choose an output size no larger than the source.")
    # 每个维度向下取偶数最多损失两个像素，除此以外保持显示比例。
    if max(width / metadata["width"], height / metadata["height"]) > min((width + 2) / metadata["width"], (height + 2) / metadata["height"]) + 1e-12:
        raise ValueError("Output dimensions must preserve the source aspect ratio, allowing even-pixel rounding.")
    duration = Fraction(count, 1) / fps
    seek = start_seconds + metadata["video_origin_seconds"] - metadata["container_start_seconds"]
    if seek < -1e-6:
        raise ValueError("The source video starts before its declared container timeline.")
    output.parent.mkdir(parents=True, exist_ok=True)
    rate = f"{fps.numerator}/{fps.denominator}"
    command = [
        get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-nostdin", "-n",
        "-ss", f"{max(0, seek):.12f}", "-i", str(source.resolve()),
        "-map", "0:v:0", "-map", "0:a:0?", "-map_metadata", "-1", "-map_chapters", "-1",
        "-vf", f"fps=fps={rate}:start_time=0:round=near:eof_action=pass,scale={width}:{height}:flags=lanczos,setsar=1",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-t", f"{float(duration):.12f}",
        "-c:a", "aac", "-ar", "48000", "-b:a", "192k", "-movflags", "+faststart",
        str(output.resolve()),
    ]
    result = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", timeout=300, creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
    if result.returncode:
        raise ValueError(f"Video conversion failed: {result.stderr.strip()[-2000:]}")
    # 流式逐帧检查实际输出；这里不会将整段 RGB 视频保存在内存。
    with av.open(str(output)) as container:
        stream = container.streams.video[0]
        frames = 0
        for frame in container.decode(stream):
            if (frame.width, frame.height) != (width, height) or frame.pts is None or frame.time_base is None:
                raise ValueError("Converted video has invalid dimensions or timestamps.")
            if frame.rotation or abs(float(frame.pts * frame.time_base - Fraction(frames, 1) / fps)) > 1e-5:
                raise ValueError("Converted video does not match its constant-frame-rate timeline.")
            frames += 1
            if frames > count:
                raise ValueError("Converted video exceeds the requested frame count.")
        if frames != count:
            raise ValueError(f"The selected source interval produced {frames} frames; {count} were required. Select an interval fully covered by source video.")
    with av.open(str(output)) as container:
        has_audio = bool(container.streams.audio)
        absolute_start = metadata["video_origin_seconds"] + start_seconds
        absolute_end = absolute_start + float(duration)
        audio_outside = (
            metadata["audio_start_seconds"] is not None and metadata["audio_start_seconds"] >= absolute_end
            or metadata["audio_end_seconds"] is not None and metadata["audio_end_seconds"] <= absolute_start
        )
        if metadata["has_audio"] and not has_audio and not audio_outside:
            raise ValueError("The source has audio in this interval, but the converted clip has no audio track.")
        if has_audio:
            audio_count = 0
            previous_time = None
            for frame in container.decode(container.streams.audio[0]):
                if frame.pts is None or frame.time_base is None:
                    raise ValueError("Converted audio has no readable timestamps.")
                timestamp = float(frame.pts * frame.time_base)
                if previous_time is not None and timestamp < previous_time:
                    raise ValueError("Converted audio timestamps move backwards.")
                previous_time = timestamp
                audio_count += frame.samples
            if audio_count == 0:
                raise ValueError("Converted audio contains no decodable samples.")
    return {
        "width": width, "height": height, "fps": float(fps), "fps_fraction": str(fps),
        "frame_count": count, "duration_seconds": float(duration),
        "audio": "source" if has_audio else "silent",
        "start_seconds": start_seconds, "end_seconds": start_seconds + float(duration),
        "requested_end_seconds": end_seconds,
    }
