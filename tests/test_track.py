import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image
from test_pipeline import cli

from vva.common import read, validate
from vva.track import follow


class TrackingTest(unittest.TestCase):
    def test_loss(self):
        blank = np.zeros((100, 150), np.uint8)
        _, _, good = follow(
            blank, blank, np.array([[50, 50], [90, 50]], np.float32), 0.8, 21
        )
        self.assertFalse(good.any())

    def test_translation(self):
        with TemporaryDirectory() as tmp:
            d = Path(tmp)
            texture = np.random.default_rng(1).integers(
                0, 256, (144, 260), dtype=np.uint8
            )
            for k in range(20):
                Image.fromarray(np.roll(texture, 3 * k, axis=1)).save(d / f"{k}.png")
            v = d / "car.mkv"
            subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-framerate",
                    "10",
                    "-i",
                    str(d / "%d.png"),
                    "-c:v",
                    "ffv1",
                    str(v),
                ],
                check=True,
            )
            cli(
                "extract", v, "--camera", "fixed", "0", "1.9", "--player", "--output", d
            )
            root = d / "car_player_0-1.9"
            cli("track", root, "--anchor", 11, "--xy", 120, 70, 90, 70)
            import json

            marks = d / "marks.json"
            payload = {
                "target": "A",
                "a": "front",
                "b": "back",
                "frames": [
                    {
                        "file": r["图片文件"],
                        "size": [260, 144],
                        "a": [90 + 3 * k, 70],
                        "b": [60 + 3 * k, 70],
                    }
                    for k, r in enumerate(validate(root))
                ],
            }
            marks.write_text(json.dumps(payload))
            cli("annotate", root, marks)
            visual = root / "sources/annotations/run-1/points.csv"
            cli("motion", root, "--points", visual, "--length", 3, "--verified-pts")
            self.assertEqual(float(validate(root)[5]["平均速度_kmh"]), 10.8)
            payload["frames"][0]["a"] = [260, 70]
            marks.write_text(json.dumps(payload))
            with self.assertRaises(ValueError):
                cli("annotate", root, marks)
            points = root / "sources/tracking/run-1/points.csv"
            vals = np.array(
                [[float(r[k]) for k in ("ax", "ay", "bx", "by")] for r in read(points)]
            )
            truth = np.array([[90 + 3 * k, 70, 60 + 3 * k, 70] for k in range(20)])
            err = np.abs(vals - truth).max()
            print("max pixel error", err)
            self.assertLess(err, 0.2)
            cli("continuity", root, "--points", points)
            cli("motion", root, "--points", points, "--length", 3, "--verified-pts")
            rows = validate(root)
            self.assertFalse(any(r["运动异常备注"] for r in rows))
            self.assertAlmostEqual(float(rows[5]["平均速度_kmh"]), 10.8, delta=0.1)
