from pathlib import Path
import unittest

import numpy as np

from clingframe.occlusion import propagate_foreground


class ForegroundInputTests(unittest.TestCase):
    def setUp(self):
        self.frames = np.zeros((3, 12, 16, 3), dtype=np.uint8)
        self.points = np.array([[6.0, 5.0]], dtype=np.float32)
        self.labels = np.array([1], dtype=np.int32)
        self.options = {
            "checkpoint_path": Path(".cache/nonexistent-sam2-checkpoint.pt"),
            "work_dir": Path(".cache/occlusion-input-tests"),
        }

    def test_prompt_must_select_a_point_inside_the_video(self):
        for point in [[16, 5], [-1, 5], [6, 12], [np.nan, 5]]:
            with self.subTest(point=point), self.assertRaises(ValueError):
                propagate_foreground(self.frames, np.array([point]), self.labels, **self.options)
        with self.assertRaisesRegex(ValueError, "include at least one foreground"):
            propagate_foreground(self.frames, self.points, np.array([0]), **self.options)

    def test_video_and_reference_frame_are_validated_before_inference(self):
        with self.assertRaisesRegex(ValueError, "RGB uint8 video"):
            propagate_foreground(self.frames.astype(np.float32), self.points, self.labels, **self.options)
        with self.assertRaisesRegex(ValueError, "RGB uint8 video"):
            propagate_foreground(self.frames[:0], self.points, self.labels, **self.options)
        with self.assertRaisesRegex(ValueError, "reference frame"):
            propagate_foreground(self.frames, self.points, self.labels, reference_frame=3, **self.options)

    def test_missing_checkpoint_stops_before_creating_intermediate_frames(self):
        with self.assertRaisesRegex(FileNotFoundError, "checkpoint is missing or empty"):
            propagate_foreground(self.frames, self.points, self.labels, **self.options)
        self.assertFalse(self.options["work_dir"].exists())


if __name__ == "__main__":
    unittest.main()
