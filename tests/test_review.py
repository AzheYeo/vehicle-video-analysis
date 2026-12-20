import tempfile
import unittest
from pathlib import Path

from PIL import Image

from vva.review import TOP, H, W, render


class Review(unittest.TestCase):
    def test_layout(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            rows = []
            marks = {}
            for i in range(26):
                path = f"{i}.png"
                Image.new("RGB", (200, 100), (i, 90, 60)).save(d / path)
                rows.append(
                    {
                        "帧序号": 101 + i,
                        "OSD时间": "08:03:01",
                        "PTS时间_s": "4.12",
                        "图片文件": path,
                    }
                )
                marks[path] = {
                    "a": [150, 55],
                    "b": [50, 55] if i != 25 else None,
                    "reason": "遮挡",
                }
            names = render(
                d, d, rows, marks, {"target": "白车", "a": "前轮心", "b": "后轮心"}
            )
            self.assertEqual(len(names), 2)
            for j, name in enumerate(names):
                with Image.open(d / name) as im:
                    self.assertEqual(im.size, (3000, 2054))
                    for k in range(25):
                        col, line = divmod(k, 5)
                        self.assertEqual(
                            im.getpixel((col * W + 300, TOP + line * H + 190)),
                            (25 * j + k, 90, 60) if 25 * j + k < 26 else (9, 25, 37),
                        )
