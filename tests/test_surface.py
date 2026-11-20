import unittest

import cv2
import numpy as np
from scipy.spatial import Delaunay

from clingframe.surface import composite_surface, inverse_uv, solve_surface


def reference_mesh():
    yy, xx = np.meshgrid([4.0, 12.0, 20.0], [4.0, 12.0, 20.0], indexing="ij")
    vertices = np.column_stack([xx.ravel(), yy.ravel()])
    return vertices, Delaunay(vertices).simplices


class SurfaceTests(unittest.TestCase):
    def test_affine_motion_and_low_confidence_vertices(self):
        reference, triangles = reference_mesh()
        affine = np.array([[1.05, -0.12, 5.0], [0.08, 0.95, 7.0]])
        expected = cv2.transform(reference[None], affine)[0]
        tracks = np.stack([reference, expected])
        confidence = np.ones((2, len(reference)))
        confidence[1, [0, 4, 8]] = 0.1
        tracks[1, [0, 4, 8]] += [800, -700]
        solution = solve_surface(reference, triangles, tracks, confidence)
        np.testing.assert_allclose(solution.vertices[0], reference, atol=1e-10)
        np.testing.assert_allclose(solution.vertices[1], expected, atol=1e-10)
        np.testing.assert_array_equal(solution.confidence, confidence)

    def test_unreliable_or_collinear_anchors_stop_surface_fitting(self):
        reference, triangles = reference_mesh()
        tracks = reference[None]
        scores = np.zeros((1, len(reference)))
        scores[0, :5] = 1
        with self.assertRaisesRegex(ValueError, "too few trustworthy"):
            solve_surface(reference, triangles, tracks, scores)
        scores[0, 3:] = 0
        with self.assertRaisesRegex(ValueError, "one line"):
            solve_surface(reference, triangles, tracks, scores, min_visible=3)

    def test_surface_foldover_stops_rendering(self):
        reference, triangles = reference_mesh()
        reflected = reference * [-1, 1] + [24, 0]
        with self.assertRaisesRegex(ValueError, "folds over"):
            solve_surface(reference, triangles, reflected[None], np.ones((1, len(reference))))
        with self.assertRaisesRegex(ValueError, "folds over"):
            inverse_uv(reference, reflected, triangles, (32, 32))

    def test_inverse_coordinates_and_foreground_occlusion(self):
        reference, triangles = reference_mesh()
        moved = reference + [5, 7]
        map_x, map_y, coverage = inverse_uv(reference, moved, triangles, (32, 32))
        self.assertTrue(coverage[19, 17])
        self.assertAlmostEqual(float(map_x[19, 17]), 12.0, places=5)
        self.assertAlmostEqual(float(map_y[19, 17]), 12.0, places=5)
        self.assertFalse(coverage[0, 0])
        frame = np.full((32, 32, 3), [20, 40, 60], dtype=np.uint8)
        artwork = np.zeros((32, 32, 4), dtype=np.uint8)
        cv2.rectangle(artwork, (8, 8), (16, 16), (255, 0, 0, 255), thickness=-1)
        occluder = np.zeros((32, 32), dtype=np.float32)
        occluder[:, 19:] = 1
        result = composite_surface(frame, artwork, map_x, map_y, coverage, occluder)
        np.testing.assert_array_equal(result[19, 17], [255, 0, 0])
        np.testing.assert_array_equal(result[19, 20], frame[19, 20])
        np.testing.assert_array_equal(result[0, 0], frame[0, 0])
        second = artwork.copy()
        second[:, :, [0, 1]] = second[:, :, [1, 0]]
        replacement = composite_surface(frame, second, map_x, map_y, coverage, occluder)
        np.testing.assert_array_equal(replacement[19, 17], [0, 255, 0])
        np.testing.assert_array_equal(replacement[19, 20], frame[19, 20])

    def test_transparent_edges_use_premultiplied_colour(self):
        frame = np.zeros((1, 2, 3), dtype=np.uint8)
        artwork = np.array([[[255, 0, 0, 255], [0, 0, 255, 0]]], dtype=np.uint8)
        original = artwork.copy()
        result = composite_surface(frame, artwork, np.array([[0.5, 1]], dtype=np.float32), np.zeros((1, 2), dtype=np.float32), np.ones((1, 2), dtype=bool))
        np.testing.assert_array_equal(result[0, 0], [128, 0, 0])
        np.testing.assert_array_equal(result[0, 1], [0, 0, 0])
        np.testing.assert_array_equal(artwork, original)

    def test_texture_coordinates_are_independent_of_video_size(self):
        texture = np.zeros((5, 9, 4), dtype=np.uint8)
        texture[:, :5] = [255, 100, 0, 255]
        texture[:, 5:] = [0, 0, 255, 0]
        source = np.full((20, 30, 3), 40, dtype=np.uint8)
        reference = np.array([[0, 0], [8, 0], [8, 4], [0, 4]], dtype=float)
        placed = np.array([[4, 4], [20, 4], [20, 12], [4, 12]], dtype=float)
        triangles = np.array([[0, 1, 2], [0, 2, 3]])
        x, y, covered = inverse_uv(reference, placed, triangles, (20, 30))
        result = composite_surface(source, texture, x, y, covered)
        np.testing.assert_array_equal(result[8, 10], [255, 100, 0])
        np.testing.assert_array_equal(result[8, 18], source[8, 18])
        np.testing.assert_array_equal(result[1, 1], source[1, 1])

    def test_invalid_geometry_and_inputs_fail_at_boundary(self):
        reference, triangles = reference_mesh()
        tracks = reference[None].copy()
        tracks[0, 0, 0] = np.nan
        with self.assertRaisesRegex(ValueError, "non-finite"):
            solve_surface(reference, triangles, tracks, np.ones((1, len(reference))))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            inverse_uv(reference, reference, np.concatenate([triangles, triangles[:1]]), (32, 32))
        with self.assertRaisesRegex(ValueError, "outside"):
            inverse_uv(reference, reference + [100, 100], triangles, (32, 32))
        frame = np.zeros((32, 32, 3), dtype=np.uint8)
        artwork = np.zeros((32, 32, 4), dtype=np.uint8)
        x, y, coverage = inverse_uv(reference, reference, triangles, (32, 32))
        with self.assertRaisesRegex(ValueError, "Foreground occlusion"):
            composite_surface(frame, artwork, x, y, coverage, np.full((32, 32), 255))


if __name__ == "__main__":
    unittest.main()
