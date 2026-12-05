import math
import unittest

from reference import cursor_delta


class CursorDeltaTests(unittest.TestCase):
    def assertDeltaAlmostEqual(self, actual, expected):
        for actual_axis, expected_axis in zip(actual, expected):
            self.assertTrue(
                math.isclose(actual_axis, expected_axis, rel_tol=1e-12, abs_tol=1e-12),
                f"{actual_axis} != {expected_axis}",
            )

    def test_curve_segments_match_reference_values(self):
        sample_period_ms = 1000 / 120
        cases = (
            ((1.0, 0.0, sample_period_ms), (10.211461565575568, 0.0)),
            ((3.0, 0.0, sample_period_ms), (72.96794234558897, 0.0)),
            ((8.0, 0.0, sample_period_ms), (276.86697439341003, 0.0)),
        )

        for inputs, expected in cases:
            with self.subTest(inputs=inputs):
                self.assertDeltaAlmostEqual(cursor_delta(*inputs), expected)

    def test_axis_symmetry_and_direction_are_preserved(self):
        sample_period_ms = 1000 / 120
        right = cursor_delta(1.0, 0.0, sample_period_ms)
        down = cursor_delta(0.0, 1.0, sample_period_ms)
        diagonal = cursor_delta(1.0, 1.0, sample_period_ms)
        left = cursor_delta(-1.0, 0.0, sample_period_ms)

        self.assertDeltaAlmostEqual(right, (down[1], 0.0))
        self.assertAlmostEqual(diagonal[0], diagonal[1])
        self.assertDeltaAlmostEqual(left, (-right[0], 0.0))

    def test_sample_intervals_shorter_than_period_use_period(self):
        sample_period_ms = 1000 / 120

        self.assertDeltaAlmostEqual(
            cursor_delta(1.0, 0.0, 0.0),
            cursor_delta(1.0, 0.0, sample_period_ms),
        )

    def test_zero_motion_has_zero_output(self):
        self.assertEqual(cursor_delta(0.0, 0.0, 1000 / 120), (0.0, 0.0))

    def test_rejects_nonfinite_motion_or_interval_and_negative_interval(self):
        for inputs in (
            (math.nan, 0.0, 1.0),
            (0.0, math.inf, 1.0),
            (0.0, 0.0, math.inf),
            (0.0, 0.0, -1.0),
        ):
            with self.subTest(inputs=inputs), self.assertRaises(ValueError):
                cursor_delta(*inputs)


if __name__ == "__main__":
    unittest.main()
