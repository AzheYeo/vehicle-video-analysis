import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np
from test_pipeline import cli

from vva.common import digest, validate
from vva.road import project, solve


class RoadTest(unittest.TestCase):
    def sample(self, x):
        K = np.array([[300, 0, 320], [0, 300, 240], [0, 0, 1.0]])
        R = np.diag([1.0, -1.0, -1.0])
        H = K @ np.column_stack((R[:, :2], -R @ np.array([x, 0, 5.0])))
        world = [[-2, -2], [2, -2], [2, 2], [-2, 2], [0, 1]]
        uv = project(H, np.array(world)).tolist()
        return {
            "mode": "camera",
            "K": K.tolist(),
            "max_error_m": 0.02,
            "world": {str(i): w for i, w in enumerate(world)},
        }, {
            "fit": {str(i): p for i, p in enumerate(uv[:4])},
            "check": {"4": uv[4]},
            "contact": project(H, np.array([[0.5, 0.5]]))[0].tolist(),
        }

    def test_geometry(self):
        for x in [0.0, 1.0]:
            case, frame = self.sample(x)
            c, r = solve(frame, case, 1, [640, 480])
            np.testing.assert_allclose(c, [x, 0], atol=1e-8)
            self.assertAlmostEqual(np.linalg.det(r["R"]), 1)
            case["mode"] = "contact"
            p, _ = solve(frame, case, 1, [640, 480])
            np.testing.assert_allclose(p, [0.5, 0.5])
            frame["check"]["4"][0] += 10
            with self.assertRaises(ValueError):
                solve(frame, case, 1, [640, 480])

    def test_mobile(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            v = d / "clip.mkv"
            subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-f",
                    "lavfi",
                    "-i",
                    "testsrc2=size=640x480:rate=10:duration=0.5",
                    "-c:v",
                    "ffv1",
                    str(v),
                ],
                check=True,
            )
            cli(
                "extract",
                v,
                "0",
                "0.4",
                "--camera",
                "dashcam",
                "--player",
                "--output",
                d,
            )
            root = d / "clip_player_0-0.4"
            p = d / "p.csv"
            p.write_text(
                "frame,ax,ay,bx,by\n"
                + "".join(f"{i},{i + 10},20,{i},20\n" for i in range(1, 6))
            )
            cli("motion", root, "--points", p, "--verified-pts", "--event", 5)
            from vva.common import read

            positions = read(root / "sources/motion/run-1/逐帧位置.csv")
            self.assertEqual(len(positions), 5)
            self.assertEqual(positions[2]["中X"], "8")
            self.assertEqual(validate(root)[1]["中点像素速度_px_s"], "10")
            with self.assertRaises(ValueError):
                cli("motion", root, "--points", p, "--length", "3", "--verified-pts")
            with self.assertRaises(ValueError):
                cli("continuity", root, "--points", p, "--correct")
            src = d / "input.json"
            sha = digest(root / "sources/extraction/manifest.json")
            case, _ = self.sample(0)
            case.update(
                manifest=sha,
                frames={str(i + 1): self.sample(i * 0.1)[1] for i in range(5)},
            )
            src.write_text(json.dumps(case))
            cli("motion", root, "--road", src, "--verified-pts")
            self.assertAlmostEqual(float(validate(root)[1]["平均速度_kmh"]), 3.6)
            src.write_text(
                json.dumps(
                    {
                        "manifest": sha,
                        "reference": "front",
                        "distance_source": "fixture",
                        "marks": [
                            {"frame": 1, "metres": 0},
                            {
                                "frame": 4,
                                "metres": 3.5,
                                "fraction": 0.5,
                                "basis": "midpoint",
                            },
                        ],
                    }
                )
            )
            cli("motion", root, "--gates", src, "--verified-pts")
            self.assertEqual(validate(root)[0]["平均速度_kmh"], "36")


class SelectionTest(unittest.TestCase):
    def test_crossing(self):
        from vva.selection import select

        data = [
            (i, i + 4, v) for i, v in enumerate([80] * 12 + [75, 70, 65, 60, 55], 1)
        ]
        r = select(data, 23, 0.05, 0.1, 3)
        self.assertEqual(r["end"], 12)
        self.assertEqual(r["transition"][0], 13)
        self.assertIn("reason", select(data, 18, 0.05, 0.1, 3))
        self.assertIn(
            "reason", select([(i, i + 1, 80) for i in range(16)], 18, 0.05, 0.1, 3)
        )
