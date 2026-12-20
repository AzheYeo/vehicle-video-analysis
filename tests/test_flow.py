import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image
from test_pipeline import cli

from vva.common import validate
from vva.flow import aggregate


class FlowTest(unittest.TestCase):
    def test_disagreement(self):
        self.assertTrue(np.isnan(aggregate([("a", 1.0), ("b", 2.0)], 0.35)[0]))

    def test_handoff(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            rng = np.random.default_rng(4)
            tex = rng.integers(0, 255, (2, 90, 140), dtype=np.uint8)
            boxes = {}
            for k in range(21):
                frame = np.zeros((300, 480), dtype=np.uint8)
                boxes[str(k + 1)] = {}
                for j in range(2):
                    if (j == 0 and k <= 12) or (j == 1 and 5 <= k <= 17):
                        x = 20 + j * 205 + (k + (k >= 9)) * (2 + j)
                        y = 10 + j * 140
                        frame[y : y + 90, x : x + 140] = tex[j]
                        boxes[str(k + 1)][str(j)] = [x, y, 140, 90]
                Image.fromarray(frame).save(d / f"{k}.png")
            v = d / "test.mkv"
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
            cli("extract", v, "0", "2", "--player", "--camera", "fixed", "--output", d)
            root = d / "test_player_0-2"
            b = d / "boxes.json"
            b.write_text(json.dumps(boxes))
            for flags in [
                [],
                ["--targets", b],
                ["--roi", 0, 0, 210, 120, "--roi", 210, 130, 270, 140],
            ]:
                cli("continuity", root, *flags)
                r = validate(root)
                self.assertAlmostEqual(float(r[9]["运动不连续倍率"]), 2, delta=0.1)
                self.assertTrue(r[9]["运动异常备注"])
                self.assertFalse(r[-1]["运动不连续倍率"])
                self.assertEqual(float(r[-1]["时间间隔倍率"]), 1)
                if "--targets" in flags:
                    self.assertEqual(r[3]["采用目标"], "0")
                    self.assertEqual(r[9]["采用目标"], "0|1")
                    self.assertEqual(r[15]["采用目标"], "1")
