from pathlib import Path
import csv
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from backfill import FIELDS, merge, read


def write(path, *rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows(rows)


class TestBackfill(unittest.TestCase):
    def test_stages(self):
        with TemporaryDirectory() as folder:
            a, b, c, patch = [Path(folder) / name for name in "abcp"]
            row = [""] * len(FIELDS)
            row[14] = "原备注"
            write(a, FIELDS, ["536", *row[1:]], ["537", *row[1:]])
            write(patch, [FIELDS[i] for i in (0, 5, 8, 10, 14)], [537, 5, 2, 2, "复核"])
            merge("continuity", a, patch, b)
            self.assertEqual(read(b)[1][537][14], "原备注；复核")
            write(patch, [FIELDS[0], FIELDS[17]], [537, 36])
            merge("speed", b, patch, c)
            result = read(c)[1]
            self.assertEqual(result[536], read(a)[1][536])
            self.assertEqual(result[537][:15], read(b)[1][537][:15])
            self.assertEqual(result[537][17], "36")
            for stage, ids in [("continuity", [537]), ("speed", [538]), ("speed", [537, 537])]:
                write(patch, [FIELDS[0], FIELDS[17]], *[[n, 36] for n in ids])
                with self.assertRaises(ValueError):
                    merge(stage, a, patch, Path(folder) / "invalid")


if __name__ == "__main__":
    unittest.main()
