from pathlib import Path
import csv
import sys
import unittest
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from crossing import crossing
from backfill import FIELDS
from check_delivery import check


class TestCrossing(unittest.TestCase):
    def test_half_open(self):
        for sign in (-1, 1):
            seq = [(i, i / 10, sign * (i - 2)) for i in (1, 2, 3)]
            self.assertIsNone(crossing(0, 0, seq[:2]))
            self.assertEqual(crossing(0, 0, seq), (2, 3, 0, .2, .2, None))
            self.assertAlmostEqual(crossing(0, 0, seq, 2)[5], 36)

    def test_interpolation(self):
        hit = crossing(0, 5.246, [(4, 5.48, -2), (5, 5.52, 3)], 2.5)
        self.assertAlmostEqual(hit[3], 5.496)
        self.assertAlmostEqual(hit[5], 36)

    def test_ambiguous(self):
        for xs in ([0, 0, 1], [-1, None, 1], [-1, 1, -1], [0]):
            self.assertIsNone(crossing(0, 0, [(i, i, x) for i, x in enumerate(xs, 1)]))

    def test_single_table(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'frames').mkdir()
            row = [''] * 63
            row[0], row[13], row[53] = '1', 'frames/frame_1.png', '未执行'
            (root / row[13]).touch()
            for value in ('0', '1'):
                row[41] = value
                with (root / '逐帧数据.csv').open('w', newline='', encoding='utf-8-sig') as f:
                    csv.writer(f).writerows([FIELDS, row])
                if value == '0':
                    self.assertEqual(check(root), 1)
                else:
                    with self.assertRaises(ValueError):
                        check(root)
