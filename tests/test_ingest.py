from fractions import Fraction
import json
from pathlib import Path
import subprocess
import unittest
from uuid import uuid4
from zipfile import ZipFile

import av
from imageio_ffmpeg import get_ffmpeg_exe
import numpy as np

from clingframe.ingest import probe_video, transcode_clip


class IngestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = Path(".cache/ingest-tests") / uuid4().hex
        cls.directory.mkdir(parents=True)
        cls.source = cls.directory / "garment.mp4"
        with ZipFile("web/public/examples/garment.clingframe") as archive:
            manifest = json.loads(archive.read("manifest.json"))
            cls.source.write_bytes(archive.read(manifest["source"]))
        cls.cloth = cls.directory / "cloth.mp4"
        with ZipFile("web/public/examples/cloth.clingframe") as archive:
            manifest = json.loads(archive.read("manifest.json"))
            cls.cloth.write_bytes(archive.read(manifest["source"]))
        cls.vfr = cls.directory / "garment-vfr-offset-with-calibration-tone.mp4"
        # 真实服装画面通过 FFmpeg 丢帧形成 VFR；正弦音轨只用于同步校准。
        command = [
            get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-nostdin", "-n",
            "-i", str(cls.source), "-itsoffset", "0.4", "-f", "lavfi", "-i",
            "sine=frequency=440:sample_rate=48000:duration=2.269333333333",
            "-map", "0:v:0", "-map", "1:a:0", "-vf", "select=not(eq(mod(n\\,5)\\,2))",
            "-fps_mode", "vfr", "-c:v", "libx264", "-crf", "12", "-c:a", "aac",
            "-output_ts_offset", "5", str(cls.vfr),
        ]
        subprocess.run(command, check=True, capture_output=True)
        cls.rotated = cls.directory / "garment-rotation-metadata.mp4"
        subprocess.run([
            get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-nostdin", "-n",
            "-display_rotation:v:0", "90", "-i", str(cls.source), "-c", "copy", str(cls.rotated),
        ], check=True, capture_output=True)
        cls.matroska = cls.directory / "garment-offset.mkv"
        subprocess.run([
            get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-nostdin", "-n",
            "-i", str(cls.source), "-c", "copy", "-output_ts_offset", "5", str(cls.matroska),
        ], check=True, capture_output=True)
        cls.video_later = cls.directory / "garment-video-after-audio.mp4"
        subprocess.run([
            get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-nostdin", "-n",
            "-itsoffset", "0.5", "-i", str(cls.source), "-f", "lavfi", "-i",
            "sine=frequency=440:sample_rate=48000:duration=3.2",
            "-map", "0:v:0", "-map", "1:a:0", "-fps_mode", "passthrough",
            "-c:v", "libx264", "-crf", "12", "-c:a", "aac",
            "-output_ts_offset", "5", str(cls.video_later),
        ], check=True, capture_output=True)

    def convert(self, source=None, **kwargs):
        parameters = {
            "start_seconds": 0.5, "end_seconds": 1.5, "width": 480, "height": 270,
            "fps": Fraction(30), "max_decoded_bytes": 128 * 1024**2,
            "max_duration_seconds": 30,
        }
        parameters.update(kwargs)
        output = self.directory / f"{uuid4().hex}.mp4"
        result = transcode_clip(source or self.source, output, **parameters)
        return output, result

    def test_real_footage_clip_has_requested_pixels_and_exact_timeline(self):
        output, result = self.convert()
        self.assertEqual(result["frame_count"], 30)
        self.assertEqual(result["duration_seconds"], 1)
        with av.open(str(output)) as container:
            frames = list(container.decode(video=0))
        self.assertEqual(len(frames), 30)
        self.assertEqual((frames[0].width, frames[0].height), (480, 270))
        with av.open(str(self.source)) as container:
            source = list(container.decode(video=0))
        # 用相同原始时刻的实际画面检查截取位置，容许有损编码的像素差异。
        for index in (0, 15, 29):
            moment = 0.5 + index / 30
            expected = min(source, key=lambda frame: abs(float(frame.time) - moment))
            expected_pixels = expected.to_ndarray(width=480, height=270, format="rgb24").astype(float)
            actual = frames[index].to_ndarray(format="rgb24").astype(float)
            self.assertLess(float(np.abs(actual - expected_pixels).mean()), 8)

    def test_vfr_nonzero_origin_and_delayed_audio_remain_synchronized(self):
        metadata = probe_video(self.vfr)
        self.assertAlmostEqual(metadata["video_origin_seconds"], 5, places=3)
        self.assertTrue(metadata["has_audio"])
        with av.open(str(self.vfr)) as container:
            times = [frame.time for frame in container.decode(video=0)]
        self.assertGreater(max(np.diff(times)), min(np.diff(times)) * 1.5)
        output, result = self.convert(self.vfr, start_seconds=0.2, end_seconds=1.7)
        self.assertEqual(result["frame_count"], 45)
        with av.open(str(output)) as container:
            audio = list(container.decode(audio=0))
        # 检查可听信号的起点，AAC 编码预热样本不代表实际声音开始。
        self.assertGreater(audio[-1].time + audio[-1].samples / audio[-1].sample_rate, 1.495)
        samples = np.concatenate([frame.to_ndarray() for frame in audio], axis=1)[0]
        onset = audio[0].time + np.flatnonzero(abs(samples) > .02)[0] / 48000
        self.assertAlmostEqual(onset, .2, delta=.005)
        peak = np.fft.rfftfreq(len(samples), 1 / 48000)[np.argmax(abs(np.fft.rfft(samples)))]
        self.assertAlmostEqual(peak, 440, delta=2)

    def test_budget_and_invalid_ranges_fail_before_creating_output(self):
        for overrides in (
            {"max_decoded_bytes": 1000}, {"start_seconds": -1}, {"end_seconds": 99},
            {"start_seconds": 1, "end_seconds": 0.5}, {"fps": Fraction(0)},
            {"width": 481}, {"width": 480, "height": 480},
        ):
            with self.subTest(overrides=overrides):
                before = set(self.directory.glob("*.mp4"))
                with self.assertRaises(ValueError):
                    self.convert(**overrides)
                self.assertEqual(before, set(self.directory.glob("*.mp4")))

    def test_clip_before_audio_begins_is_a_valid_silent_clip(self):
        output, result = self.convert(self.vfr, start_seconds=0, end_seconds=.2)
        self.assertEqual(result["audio"], "silent")
        with av.open(str(output)) as container:
            self.assertEqual(len(container.streams.audio), 0)

    def test_rotated_source_uses_display_dimensions_and_correct_pixels(self):
        metadata = probe_video(self.rotated)
        self.assertEqual((metadata["width"], metadata["height"]), (540, 960))
        self.assertEqual(metadata["rotation_degrees"], 90)
        output, _ = self.convert(self.rotated, width=270, height=480)
        with av.open(str(output)) as container:
            frame = next(container.decode(video=0))
            self.assertEqual(frame.rotation, 0)
            actual = frame.to_ndarray(format="rgb24").astype(float)
        with av.open(str(self.source)) as container:
            expected = min(container.decode(video=0), key=lambda candidate: abs(candidate.time - .5))
            expected_pixels = np.rot90(expected.to_ndarray(width=480, height=270, format="rgb24")).astype(float)
        self.assertLess(float(np.abs(actual - expected_pixels).mean()), 8)

    def test_video_origin_after_audio_still_selects_requested_frames(self):
        metadata = probe_video(self.video_later)
        self.assertGreater(metadata["video_origin_seconds"], metadata["container_start_seconds"] + .49)
        output, result = self.convert(self.video_later)
        self.assertEqual(result["frame_count"], 30)
        with av.open(str(output)) as container:
            actual = next(container.decode(video=0)).to_ndarray(format="rgb24").astype(float)
        with av.open(str(self.source)) as container:
            expected = min(container.decode(video=0), key=lambda candidate: abs(candidate.time - .5))
            expected_pixels = expected.to_ndarray(width=480, height=270, format="rgb24").astype(float)
        self.assertLess(float(np.abs(actual - expected_pixels).mean()), 8)

    def test_matroska_duration_excludes_nonzero_timeline_origin(self):
        with av.open(str(self.matroska)) as container:
            self.assertIsNone(container.streams.video[0].duration)
        metadata = probe_video(self.matroska)
        self.assertAlmostEqual(metadata["duration_seconds"], 2.669, delta=.002)
        self.assertAlmostEqual(metadata["video_origin_seconds"], 5, places=3)
        _, result = self.convert(self.matroska)
        self.assertEqual(result["frame_count"], 30)
        with self.assertRaisesRegex(ValueError, "extends beyond"):
            self.convert(self.matroska, end_seconds=3)

    def test_existing_destination_is_preserved(self):
        original = self.source.read_bytes()
        with self.assertRaises(FileExistsError):
            transcode_clip(self.source, self.source, start_seconds=0, end_seconds=1,
                           width=480, height=270, fps=Fraction(30),
                           max_decoded_bytes=128 * 1024**2, max_duration_seconds=30)
        self.assertEqual(self.source.read_bytes(), original)

    def test_fractional_rate_quantizes_end_without_extending_selection(self):
        _, result = self.convert(fps=Fraction(30000, 1001), start_seconds=0, end_seconds=1)
        self.assertEqual(result["frame_count"], 29)
        self.assertEqual(result["fps_fraction"], "30000/1001")
        self.assertLessEqual(result["end_seconds"], 1)

    def test_full_cloth_and_tail_clips_preserve_the_actual_final_frame(self):
        with av.open(str(self.cloth)) as container:
            expected = {
                index: frame.to_ndarray(format="rgb24").astype(np.float32)
                for index, frame in enumerate(container.decode(video=0)) if index in (62, 63)
            }
        self.assertEqual(set(expected), {62, 63})
        for start_frame in (0, 30):
            with self.subTest(start_frame=start_frame):
                output, result = self.convert(
                    self.cloth, start_seconds=start_frame / 12, end_seconds=64 / 12,
                    width=1224, height=1024, fps=Fraction(12), max_decoded_bytes=2 * 1024**3,
                )
                self.assertEqual(result["frame_count"], 64 - start_frame)
                with av.open(str(output)) as container:
                    count = 0
                    for frame in container.decode(video=0):
                        count += 1
                        last = frame
                self.assertEqual(count, 64 - start_frame)
                self.assertAlmostEqual(last.time, (63 - start_frame) / 12, places=6)
                actual = last.to_ndarray(format="rgb24").astype(np.float32)
                final_error = float(np.abs(actual - expected[63]).mean())
                previous_error = float(np.abs(actual - expected[62]).mean())
                self.assertLess(final_error, 5)
                self.assertLess(final_error, previous_error)


if __name__ == "__main__":
    unittest.main()
