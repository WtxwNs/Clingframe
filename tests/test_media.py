from fractions import Fraction
from pathlib import Path
import unittest
from uuid import uuid4

import av
import numpy as np

from clingframe.media import read_video, write_video


def signal_source(path: Path, *, video_origin: Fraction, audio_origin: Fraction, channels: int = 2, container_format: str = "mov"):
    sample_rate = 44100
    layout = "mono" if channels == 1 else "stereo"
    with av.open(str(path), "w", format=container_format) as container:
        video = container.add_stream("libx264", rate=24)
        video.width, video.height, video.pix_fmt = 32, 24, "yuv420p"
        audio = container.add_stream("pcm_s16le", rate=sample_rate)
        audio.layout = layout
        # 数学色块仅用于承载音频时间轴测试，不代表相机输入。
        for index in range(48):
            frame = av.VideoFrame.from_ndarray(np.full((24, 32, 3), [48, 96, 144], dtype=np.uint8), format="rgb24")
            frame.pts = index + int(video_origin * 24)
            frame.time_base = Fraction(1, 24)
            for packet in video.encode(frame):
                container.mux(packet)
        for packet in video.encode():
            container.mux(packet)
        samples = int(sample_rate * 2)
        times = np.arange(samples) / sample_rate
        wave = np.stack([np.sin(2 * np.pi * frequency * times) * 0.4 for frequency in [440, 880][:channels]])
        for offset in range(0, samples, 1024):
            packed = np.rint(wave[:, offset:offset + 1024].T.reshape(1, -1) * 32767).astype(np.int16)
            frame = av.AudioFrame.from_ndarray(packed, format="s16", layout=layout)
            frame.sample_rate = sample_rate
            frame.time_base = Fraction(1, sample_rate)
            frame.pts = offset + int(audio_origin * sample_rate)
            for packet in audio.encode(frame):
                container.mux(packet)
        for packet in audio.encode():
            container.mux(packet)


def decoded_audio(path: Path):
    with av.open(str(path)) as container:
        stream = container.streams.audio[0]
        frames = list(container.decode(stream))
        return np.concatenate([frame.to_ndarray() for frame in frames], axis=1), frames[0].sample_rate, frames[0].time, stream.duration * stream.time_base


class MediaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = Path(".cache/media-tests") / uuid4().hex
        cls.directory.mkdir(parents=True)

    def test_audio_is_cropped_and_stereo_timing_survives_resampling(self):
        source = self.directory / "stereo-mathematical-signal.mov"
        signal_source(source, video_origin=Fraction(1), audio_origin=Fraction(3, 4))
        video = read_video(source, limit=12)
        destination = self.directory / "stereo-cropped.mp4"
        self.assertTrue(write_video(destination, video.frames, video.fps, audio_source=source))
        output = read_video(destination)
        self.assertEqual(output.fps, Fraction(24))
        self.assertEqual(len(output.frames), 12)
        samples, rate, first_time, duration = decoded_audio(destination)
        self.assertEqual((samples.shape[0], rate), (2, 48000))
        self.assertEqual(first_time, 0)
        self.assertAlmostEqual(float(duration), 0.5, places=4)
        indices = np.arange(1000, 22000)
        source_times = indices / rate + 0.25
        for channel, frequency in enumerate([440, 880]):
            expected = np.sin(2 * np.pi * frequency * source_times)
            self.assertGreater(np.corrcoef(samples[channel, indices], expected)[0, 1], 0.98)

    def test_late_mono_audio_keeps_its_offset(self):
        source = self.directory / "delayed-mathematical-signal.mov"
        signal_source(source, video_origin=Fraction(1, 2), audio_origin=Fraction(3, 4), channels=1)
        video = read_video(source, limit=12)
        destination = self.directory / "mono-delayed.mp4"
        self.assertTrue(write_video(destination, video.frames, video.fps, audio_source=source))
        samples, rate, first_time, duration = decoded_audio(destination)
        self.assertEqual(samples.shape[0], 1)
        self.assertEqual(first_time, 0)
        self.assertAlmostEqual(float(duration), 0.5, places=4)
        self.assertLess(float(np.max(np.abs(samples[0, :int(rate * 0.22)]))), 0.005)
        self.assertGreater(float(np.sqrt(np.mean(samples[0, int(rate * 0.28):int(rate * 0.45)] ** 2))), 0.2)

    def test_millisecond_container_timestamps_preserve_continuous_audio(self):
        source = self.directory / "coarse-timestamps-mathematical-signal.mkv"
        signal_source(source, video_origin=Fraction(1), audio_origin=Fraction(3, 4), container_format="matroska")
        video = read_video(source, limit=12)
        destination = self.directory / "coarse-timestamps.mp4"
        self.assertTrue(write_video(destination, video.frames, video.fps, audio_source=source))
        samples, rate, _, _ = decoded_audio(destination)
        indices = np.arange(1000, 22000)
        for channel, frequency in enumerate([440, 880]):
            expected = np.sin(2 * np.pi * frequency * (indices / rate + 0.25))
            self.assertGreater(np.corrcoef(samples[channel, indices], expected)[0, 1], 0.98)

    def test_silent_source_reports_no_audio_and_invalid_export_stops(self):
        frames = np.full((4, 24, 32, 3), 80, dtype=np.uint8)
        source = self.directory / "mathematical-color.mp4"
        self.assertFalse(write_video(source, frames, Fraction(24)))
        destination = self.directory / "silent-copy.mp4"
        self.assertFalse(write_video(destination, frames, Fraction(24), audio_source=source))
        with av.open(str(destination)) as container:
            self.assertEqual(len(container.streams.audio), 0)
        with self.assertRaisesRegex(ValueError, "different from the source"):
            write_video(source, frames, Fraction(24), audio_source=source)
        with self.assertRaisesRegex(ValueError, "even video"):
            write_video(destination, frames[:, :, :-1], Fraction(24))
        with self.assertRaisesRegex(ValueError, "positive"):
            write_video(destination, frames, Fraction(0))
        with self.assertRaisesRegex(ValueError, "at least two"):
            read_video(source, limit=0)


if __name__ == "__main__":
    unittest.main()
