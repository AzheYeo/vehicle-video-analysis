import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from PIL import Image

from vva.__main__ import main
from vva.common import FIG, TABLE, read, validate
from vva.motion import match


def cli(*args):
    with patch.object(sys, "argv", ["vva", *map(str, args)]):
        main()


class Test(unittest.TestCase):
    def test_projective(self):
        # Constant speed, nonlinear pixel motion, exact four-frame crossing.
        x = np.arange(30, dtype=float)
        project = lambda s: 800 / (50 - s)
        p = np.zeros((len(x), 2, 2))
        p[:, 0, 0] = project(x + 4)
        p[:, 1, 0] = project(x)
        pairs, _ = match(p, x, 1)
        self.assertEqual(len(pairs), 26)
        for i, _, _, _, end, _ in pairs:
            self.assertEqual(end - i, 4)
        p[9, 0, 1] = 20
        with self.assertRaises(ValueError):
            match(p, x, 1)

    def test_varying(self):
        t = np.arange(20, dtype=float)
        p = np.zeros((len(t), 2, 2))
        p[:, 1, 0] = t**2
        p[:, 0, 0] = t**2 + 12
        pairs, _ = match(p, t, 0.1)
        spans = [end - i for i, _, _, _, end, _ in pairs]
        self.assertTrue(np.all(np.diff(spans) < 0))
        self.assertAlmostEqual(spans[0], 3 + 3 / 7)

    def test_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            v = base / "sample.mp4"
            subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-f",
                    "lavfi",
                    "-i",
                    "testsrc2=size=320x180:rate=10:duration=4",
                    "-c:v",
                    "libx264",
                    "-bf",
                    "2",
                    str(v),
                ],
                check=True,
            )
            osd = base / "osd.csv"
            osd.write_text(
                "frame,osd\n"
                + "".join(f"{i + 1},14:32:{i // 10 + 14:02}\n" for i in range(40))
            )
            cli(
                "extract",
                v,
                "--camera",
                "fixed",
                "14:32:15",
                "14:32:16",
                "--osd",
                osd,
                "--output",
                base,
            )
            root = base / "sample_143215-143216"
            rows = validate(root)
            self.assertEqual([r["帧序号"] for r in rows], list(map(str, range(11, 31))))
            self.assertEqual(rows[0]["OSD秒间帧序号"], "1")
            self.assertEqual(float(rows[0]["相邻PTS差_s"]), 0.1)
            self.assertEqual(len(list(root.iterdir())), 4)
            self.assertEqual(
                [
                    x.split("：")[0]
                    for x in (root / "info.txt").read_text().splitlines()[:7]
                ],
                [
                    "文件名称",
                    "SHA-256",
                    "MD5",
                    "文件大小",
                    "播放时长",
                    "分辨率",
                    "帧频率",
                ],
            )

            def points(name, peak):
                src = base / name
                src.write_text(
                    "frame,ax,ay,bx,by\n"
                    + "".join(
                        f"{k},{x + 25},80,{x},80\n"
                        for k in range(11, 31)
                        for x in [10 * (k - 10 + int(peak and k >= 16))]
                    )
                )
                return src

            normal = points("normal.csv", False)
            anomaly = points("anomaly.csv", True)
            cli("continuity", root, "--points", anomaly, "--correct", "--period", "8")
            rows = validate(root)
            self.assertEqual(rows[5]["修正后OSD秒间帧序号"], "7")
            self.assertEqual(rows[10]["修正后OSD秒间帧序号"], "1")
            self.assertEqual(float(rows[5]["运动不连续倍率"]), 2.0)
            self.assertEqual(float(rows[5]["时间间隔倍率"]), 1.0)
            cli("motion", root, "--points", normal, "--verified-pts")
            self.assertEqual(float(read(root / TABLE)[1]["中点像素速度_px_s"]), 100.0)
            cli("motion", root, "--points", normal, "--verified-pts", "--length", "2.5")
            rows = validate(root)
            self.assertEqual(len(list(root.iterdir())), 6)
            self.assertEqual(rows[5]["推定帧间隔增量"], "2")
            self.assertEqual(rows[0]["平均速度_kmh"], "36")
            self.assertEqual(rows[-1]["平均速度_kmh"], "")
            for file in FIG.values():
                with Image.open(root / file) as im:
                    im.verify()
            cli("continuity", root, "--box", 10, 10, 80, 60)
            self.assertEqual(validate(root)[0]["平均速度_kmh"], "36")
            self.assertEqual(len(list(root.glob("*.csv"))), 1)
            with self.assertRaises(ValueError):
                cli("motion", root, "--points", normal, "--length", "2.5")
            self.assertEqual(validate(root)[0]["平均速度_kmh"], "36")
            cli(
                "extract",
                v,
                "--camera",
                "fixed",
                "1",
                "1.2",
                "--player",
                "--output",
                base,
            )
            self.assertEqual(len(validate(base / "sample_player_1-1.2")), 3)
            (root / rows[0]["图片文件"]).write_bytes(
                (root / rows[2]["图片文件"]).read_bytes()
            )
            with self.assertRaises(ValueError):
                validate(root)


class OSDTest(unittest.TestCase):
    def test_read_osd(self):
        import shutil

        from PIL import ImageDraw, ImageFont

        if not shutil.which("tesseract"):
            self.skipTest("requires tesseract")
        try:
            font = ImageFont.truetype("DejaVuSansMono.ttf", 44)
        except OSError:
            self.skipTest("requires DejaVuSansMono")
        with tempfile.TemporaryDirectory() as dst:
            d = Path(dst)
            for i, s in enumerate(["14:32:14", "14:32:15", "14:32:15", "14:32:16"]):
                im = Image.new("RGB", (240, 64), "white")
                ImageDraw.Draw(im).text((8, 0), s, fill="black", font=font)
                im.save(d / f"{i}.png")
            v = d / "clip.mkv"
            subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-framerate",
                    "2",
                    "-i",
                    str(d / "%d.png"),
                    "-c:v",
                    "ffv1",
                    str(v),
                ],
                check=True,
            )
            cli(
                "extract",
                v,
                "14:32:15",
                "14:32:15",
                "--roi",
                0,
                0,
                240,
                64,
                "--output",
                dst,
            )
            rows = validate(d / "clip_143215-143215")
            self.assertEqual([r["帧序号"] for r in rows], ["2", "3"])
            self.assertEqual(rows[1]["相邻画面完全一致"], "是")
