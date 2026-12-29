"""Validate the static delivery structure, not browser behavior."""
import csv
from html.parser import HTMLParser
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]


class Layout(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []

    def handle_starttag(self, tag, attrs):
        name = dict(attrs).get("id")
        if name:
            self.ids.append((tag, name))


def controls(source):
    page = Layout()
    page.feed(source)
    return page.ids


def check(folder):
    master = folder / "逐帧数据.csv"
    if list(folder.rglob("*.csv")) != [master]:
        raise ValueError("仅允许根目录一份逐帧数据.csv")
    with master.open(encoding="utf-8-sig", newline="") as stream:
        fields = next(csv.reader(stream), [])
    expected = (ROOT / "templates/frames.csv").read_text(encoding="utf-8-sig").strip().split(",")
    if fields != expected or len(fields) != 63:
        raise ValueError("字段或顺序不匹配")
    base = (ROOT / "templates/two-point.html").read_text(encoding="utf8")
    pages = list(folder.glob("*_双参考点过线法_交互复核.html"))
    if not pages:
        raise ValueError("未找到双参考点复核页")
    for page in pages:
        text = page.read_text(encoding="utf-8-sig")
        if any(token in text for token in ("{{视频文件名}}", "{{测量数据}}", "{{本地交互脚本}}")):
            raise ValueError("模板未填完")
        if controls(text) != controls(base):
            raise ValueError("页面控件或顺序与模板不同")


if __name__ == "__main__":
    check(Path(sys.argv[1]))
    print("OK")
