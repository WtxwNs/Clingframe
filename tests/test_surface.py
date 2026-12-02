import unittest
from pathlib import Path

import cv2
import numpy as np
from scipy.spatial import Delaunay

from clingframe.surface import SurfaceMap, composite_surface, inverse_uv, solve_surface


def reference_mesh():
    yy, xx = np.meshgrid([4.0, 12.0, 20.0], [4.0, 12.0, 20.0], indexing="ij")
    vertices = np.column_stack([xx.ravel(), yy.ravel()])
    return vertices, Delaunay(vertices).simplices


class SurfaceTests(unittest.TestCase):
    # 这些坐标构造检查已知数学运动，不代表相机视频或模型预测。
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

    def test_bounded_hidden_interval_preserves_linear_motion_and_observations(self):
        reference, triangles = reference_mesh()
        expected = np.stack([reference + [2.0 * frame, -0.5 * frame] for frame in range(7)])
        tracks = expected.copy()
        confidence = np.ones(tracks.shape[:2])
        confidence[2:5, 4] = 0
        tracks[2:5, 4] += [900, -800]
        solution = solve_surface(reference, triangles, tracks, confidence)
        np.testing.assert_allclose(solution.vertices, expected, atol=1e-10)
        np.testing.assert_array_equal(solution.vertices[confidence == 1], tracks[confidence == 1])
        np.testing.assert_array_equal(solution.confidence, confidence)
        np.testing.assert_allclose(np.diff(solution.vertices[:, 4], axis=0), np.tile([2, -0.5], (6, 1)), atol=1e-10)

        measured = expected.copy()
        measured[:, 4, 0] += np.arange(7) ** 2 * 0.1
        unchanged = solve_surface(reference, triangles, measured, np.ones(tracks.shape[:2]))
        np.testing.assert_array_equal(unchanged.vertices, measured)

    def test_prefix_and_suffix_hidden_intervals_follow_affine_support(self):
        reference, triangles = reference_mesh()
        expected = np.stack([
            cv2.transform(reference[None], np.array([
                [1 + 0.02 * frame, -0.01 * frame, 0.4 * frame],
                [0.01 * frame, 1 - 0.01 * frame, 0.2 * frame],
            ]))[0]
            for frame in range(6)
        ])
        expected[:, 4] += [0.5, -0.4]
        tracks = expected.copy()
        confidence = np.ones(tracks.shape[:2])
        confidence[[0, 1, 4, 5], 4] = 0
        tracks[[0, 1, 4, 5], 4] += [900, -800]
        solution = solve_surface(reference, triangles, tracks, confidence)
        np.testing.assert_allclose(solution.vertices, expected, atol=1e-10)
        np.testing.assert_array_equal(solution.vertices[confidence == 1], tracks[confidence == 1])

    def test_unobserved_vertex_and_insufficient_continuous_support_fail(self):
        reference, triangles = reference_mesh()
        tracks = np.repeat(reference[None], 5, axis=0)
        confidence = np.ones(tracks.shape[:2])
        confidence[:, 4] = 0
        with self.assertRaisesRegex(ValueError, "no trustworthy observation"):
            solve_surface(reference, triangles, tracks, confidence)

        confidence[:] = 1
        confidence[2:, 8] = 0
        confidence[np.arange(5), np.arange(5)] = 0
        self.assertTrue(np.all((confidence >= 0.6).sum(axis=1) >= 6))
        with self.assertRaisesRegex(ValueError, "continuously visible supporting anchors"):
            solve_surface(reference, triangles, tracks, confidence)

    def test_bounded_hidden_vertex_follows_nonlinear_global_motion(self):
        reference, triangles = reference_mesh()
        expected = np.stack([
            cv2.transform(reference[None], np.array([
                [1 + 0.1 * np.sin(frame), -0.2 * np.sin(frame), 20 * np.sin(frame)],
                [0.2 * np.sin(frame), 1 + 0.1 * np.sin(frame), 5 * np.cos(frame)],
            ]))[0]
            for frame in range(9)
        ])
        tracks = expected.copy()
        confidence = np.ones(tracks.shape[:2])
        confidence[2:7, 4] = 0
        tracks[2:7, 4] += [800, -700]
        solution = solve_surface(reference, triangles, tracks, confidence)
        np.testing.assert_allclose(solution.vertices, expected, atol=1e-10)
        np.testing.assert_array_equal(solution.vertices[confidence == 1], tracks[confidence == 1])

    def test_bounded_motion_coordinate_system_rejects_singular_or_reflected_motion(self):
        reference, triangles = reference_mesh()
        confidence = np.ones((3, len(reference)))
        confidence[1, 4] = 0
        for x_scale in (0, -1):
            with self.subTest(x_scale=x_scale):
                tracks = np.repeat(reference[None], 3, axis=0)
                tracks[1, :, 0] *= x_scale
                with self.assertRaisesRegex(ValueError, "coordinate system is singular or reverses orientation at frame 1"):
                    solve_surface(reference, triangles, tracks, confidence)

    def test_fully_observed_curved_surface_needs_no_global_affine_coordinate_system(self):
        reference, triangles = reference_mesh()
        angle = (reference[:, 0] - 12) / 8 * 0.8 * np.pi
        radius = 40 - (reference[:, 1] - 12)
        positions = np.column_stack([radius * np.cos(angle), radius * np.sin(angle)])
        affine, _, _, _ = np.linalg.lstsq(np.column_stack([reference, np.ones(len(reference))]), positions, rcond=None)
        self.assertLess(np.linalg.det(affine[:2]), 0)
        solution = solve_surface(reference, triangles, positions[None], np.ones((1, len(reference))))
        np.testing.assert_array_equal(solution.vertices[0], positions)

    def test_imported_garment_real_tracks_preserve_observations_and_surface_orientation(self):
        fixture = Path(__file__).parent / 'data' / 'garment-imported-tracks.npz'
        with np.load(fixture, allow_pickle=False) as saved:
            reference, triangles = saved['reference'], saved['triangles']
            tracks, confidence = saved['tracks'], saved['confidence']
        self.assertEqual(tracks.shape, (80, 49, 2))
        self.assertTrue(np.all(confidence[42:77, 1] < 0.6))
        solution = solve_surface(reference, triangles, tracks, confidence)
        np.testing.assert_array_equal(solution.vertices[confidence >= 0.6], tracks[confidence >= 0.6])
        np.testing.assert_array_equal(solution.confidence, confidence)
        a, b, c = (solution.vertices[:, solution.triangles[:, index]] for index in range(3))
        ab, ac = b - a, c - a
        actual_areas = ab[..., 0] * ac[..., 1] - ab[..., 1] * ac[..., 0]
        ra, rb, rc = (reference[solution.triangles[:, index]] for index in range(3))
        rab, rac = rb - ra, rc - ra
        reference_areas = rab[:, 0] * rac[:, 1] - rab[:, 1] * rac[:, 0]
        self.assertTrue(np.all(actual_areas > np.maximum(reference_areas * 1e-5, 1e-8)))

    def test_inverted_trusted_triangle_fails_with_hidden_vertices(self):
        reference, triangles = reference_mesh()
        tracks = np.repeat(reference[None], 3, axis=0)
        confidence = np.ones(tracks.shape[:2])
        confidence[1, 4] = 0
        tracks[1, [0, 1]] = tracks[1, [1, 0]]
        with self.assertRaisesRegex(ValueError, "folds over.*frame 1"):
            solve_surface(reference, triangles, tracks, confidence)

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
            inverse_uv(reference, reflected, triangles, (32, 32), confidence=np.ones(len(reference)))

    def test_inverse_coordinates_and_foreground_occlusion(self):
        reference, triangles = reference_mesh()
        moved = reference + [5, 7]
        mapping = inverse_uv(reference, moved, triangles, (32, 32), confidence=np.ones(len(reference)))
        self.assertTrue(mapping.coverage[19, 17])
        self.assertAlmostEqual(float(mapping.map_x[19, 17]), 12.0, places=5)
        self.assertAlmostEqual(float(mapping.map_y[19, 17]), 12.0, places=5)
        self.assertFalse(mapping.coverage[0, 0])
        frame = np.full((32, 32, 3), [20, 40, 60], dtype=np.uint8)
        artwork = np.zeros((32, 32, 4), dtype=np.uint8)
        cv2.rectangle(artwork, (8, 8), (16, 16), (255, 0, 0, 255), thickness=-1)
        occluder = np.zeros((32, 32), dtype=np.float32)
        occluder[:, 19:] = 1
        result = composite_surface(frame, artwork, mapping, occluder)
        np.testing.assert_array_equal(result[19, 17], [255, 0, 0])
        np.testing.assert_array_equal(result[19, 20], frame[19, 20])
        np.testing.assert_array_equal(result[0, 0], frame[0, 0])
        second = artwork.copy()
        second[:, :, [0, 1]] = second[:, :, [1, 0]]
        replacement = composite_surface(frame, second, mapping, occluder)
        np.testing.assert_array_equal(replacement[19, 17], [0, 255, 0])
        np.testing.assert_array_equal(replacement[19, 20], frame[19, 20])

    def test_transparent_edges_use_premultiplied_colour(self):
        frame = np.zeros((1, 2, 3), dtype=np.uint8)
        artwork = np.array([[[255, 0, 0, 255], [0, 0, 255, 0]]], dtype=np.uint8)
        original = artwork.copy()
        mapping = SurfaceMap(np.array([[0.5, 1]], dtype=np.float32), np.zeros((1, 2), dtype=np.float32), np.ones((1, 2), dtype=bool), np.ones((1, 2), dtype=np.float32))
        result = composite_surface(frame, artwork, mapping)
        np.testing.assert_array_equal(result[0, 0], [128, 0, 0])
        np.testing.assert_array_equal(result[0, 1], [0, 0, 0])
        np.testing.assert_array_equal(artwork, original)
        faded_mapping = SurfaceMap(mapping.map_x, mapping.map_y, mapping.coverage, np.full((1, 2), 0.375, dtype=np.float32))
        faded = composite_surface(frame, artwork, faded_mapping)
        np.testing.assert_array_equal(faded[0, 0], [64, 0, 0])
        np.testing.assert_array_equal(faded[0, 1], [0, 0, 0])

    def test_triangle_confidence_interpolation_protects_source_pixels(self):
        reference = np.array([[0, 0], [16, 0], [0, 16]], dtype=float)
        placed = np.array([[4, 4], [28, 4], [4, 20]], dtype=float)
        triangles = np.array([[0, 1, 2]])
        mapping = inverse_uv(reference, placed, triangles, (24, 32), confidence=np.array([0.0, 1.0, 0.0]))
        self.assertAlmostEqual(float(mapping.confidence[8, 13]), 0.375, places=6)
        self.assertAlmostEqual(float(mapping.confidence[8, 10]), 0.25, places=6)
        frame = np.full((24, 32, 3), [20, 40, 60], dtype=np.uint8)
        artwork = np.full((17, 17, 4), [220, 80, 100, 255], dtype=np.uint8)
        result = composite_surface(frame, artwork, mapping)
        np.testing.assert_array_equal(result[8, 10], frame[8, 10])
        np.testing.assert_array_equal(result[8, 13], [120, 60, 80])
        np.testing.assert_array_equal(result[8, 16], [220, 80, 100])
        protected = mapping.confidence <= 0.3
        np.testing.assert_array_equal(result[protected], frame[protected])
        occlusion = np.zeros((24, 32), dtype=np.float32)
        occlusion[8, 13] = 1
        masked = composite_surface(frame, artwork, mapping, occlusion)
        np.testing.assert_array_equal(masked[8, 13], frame[8, 13])

    def test_texture_coordinates_are_independent_of_video_size(self):
        texture = np.zeros((5, 9, 4), dtype=np.uint8)
        texture[:, :5] = [255, 100, 0, 255]
        texture[:, 5:] = [0, 0, 255, 0]
        source = np.full((20, 30, 3), 40, dtype=np.uint8)
        reference = np.array([[0, 0], [8, 0], [8, 4], [0, 4]], dtype=float)
        placed = np.array([[4, 4], [20, 4], [20, 12], [4, 12]], dtype=float)
        triangles = np.array([[0, 1, 2], [0, 2, 3]])
        mapping = inverse_uv(reference, placed, triangles, (20, 30), confidence=np.ones(len(reference)))
        result = composite_surface(source, texture, mapping)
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
            inverse_uv(reference, reference, np.concatenate([triangles, triangles[:1]]), (32, 32), confidence=np.ones(len(reference)))
        with self.assertRaisesRegex(ValueError, "outside"):
            inverse_uv(reference, reference + [100, 100], triangles, (32, 32), confidence=np.ones(len(reference)))
        with self.assertRaisesRegex(ValueError, "vertex needs"):
            inverse_uv(reference, reference, triangles, (32, 32), confidence=np.full(len(reference), np.nan))
        frame = np.zeros((32, 32, 3), dtype=np.uint8)
        artwork = np.zeros((32, 32, 4), dtype=np.uint8)
        mapping = inverse_uv(reference, reference, triangles, (32, 32), confidence=np.ones(len(reference)))
        with self.assertRaisesRegex(ValueError, "Foreground occlusion"):
            composite_surface(frame, artwork, mapping, np.full((32, 32), 255))
        with self.assertRaisesRegex(ValueError, "confidence threshold"):
            composite_surface(frame, artwork, mapping, confidence_threshold=np.nan)


if __name__ == "__main__":
    unittest.main()
