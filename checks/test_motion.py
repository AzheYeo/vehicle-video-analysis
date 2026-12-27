from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from motion_ratio import aggregate, point_ratio


class MotionTests(unittest.TestCase):
    def test_time_and_displacement(self):
        for dt, distance, expected in [(2, 20, 1), (1, 20, 2), (1, 0, 0)]:
            times = [0, 1, 2, 2+dt, 3+dt, 4+dt]
            values = [10, 10, distance, 10, 10]
            self.assertAlmostEqual(point_ratio(times, values, min_expected=1), expected)

    def test_gaps(self):
        for times in ([0, 1, 2, 2, 3, 4], [0, 1, None, 3, 4, 5]):
            self.assertIsNone(point_ratio(times, [10]*5, min_expected=1))
        self.assertEqual(aggregate([1, 1, 1, 1, None]), (4, None, None))
        self.assertEqual(aggregate([1, 1, 1, 1, 90]), (5, 1, 0))

    def test_variable_intervals(self):
        times = [0, 1, 3, 4, 7, 8]
        delta = [b*b-a*a for a, b in zip(times, times[1:])]
        self.assertAlmostEqual(point_ratio(times, delta, min_expected=0), 1)
