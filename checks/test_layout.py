from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from check_layout import ROOT, check


class LayoutTest(unittest.TestCase):
    def test_contract(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            master = folder / "逐帧数据.csv"
            header = (ROOT / "templates/frames.csv").read_text(encoding="utf8")
            master.write_text(header, encoding="utf8")
            html = folder / "1-6_双参考点过线法_交互复核.html"
            sample = (ROOT / "templates/two-point.html").read_text(encoding="utf8")
            for key in ("视频文件名", "测量数据", "本地交互脚本"):
                sample = sample.replace("{{" + key + "}}", "demo")
            html.write_text(sample, encoding="utf8")
            check(folder)
            html.write_text(sample.replace('id="scrub"', ''), encoding="utf8")
            with self.assertRaises(ValueError):
                check(folder)
            html.write_text(sample, encoding="utf8")
            master.write_text(header.replace("帧序号,PTS时间_s", "PTS时间_s,帧序号"), encoding="utf8")
            with self.assertRaises(ValueError):
                check(folder)
            master.write_text(header, encoding="utf8")
            (folder / "extra.csv").touch()
            with self.assertRaises(ValueError):
                check(folder)
