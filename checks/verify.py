from pathlib import Path
import re
import sys
from math import isclose

root = Path(__file__).resolve().parents[1]
keys = "文件名称 SHA-256 MD5 文件大小 播放时长 分辨率 帧频率".split()


def header(path):
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    if len(lines) > 7 and lines[7].strip():
        raise ValueError("扩展摘要前需空一行")
    lines = lines[:7]
    if len(lines) != 7:
        raise ValueError("info.txt 缺少必需的七行")
    for i, (key, line) in enumerate(zip(keys, lines), 1):
        name, sep, value = line.partition("：")
        if name != key or not sep or not value.strip():
            raise ValueError(f"第 {i} 行应填写 {key}")
    return lines


skills = root / ".agents/skills"
expected = {"video-frame-extraction", "video-motion-continuity", "monitor-speed", "dashcam-speed"}
if {p.parent.name for p in skills.glob("*/SKILL.md")} != expected:
    raise ValueError("四个技能入口与调度不一致")
for name in expected:
    spec = (skills / name / "SKILL.md").read_text(encoding="utf8")
    if not spec.startswith(f"---\nname: {name}\ndescription: "):
        raise ValueError(f"技能元数据错误 {name}")

sample = header(root / "templates/info.txt")
contract = (root / "shared/data-contract.md").read_text(encoding="utf8")
if [x.rstrip() for x in contract.splitlines()[4:11]] != sample:
    raise ValueError("info.txt 模板与规范不一致")
if (root / "templates/frames.csv").read_text(encoding="utf8").strip() not in contract.splitlines():
    raise ValueError("逐帧表头与规范不一致")
for folder in ("shared", "methods", "templates", "checks", ".agents", "."):
    for page in (root / folder).glob("*.md" if folder == "." else "**/*.md"):
        for link in re.findall(r"\]\(([^)#]+)\)", page.read_text(encoding="utf8")):
            if "://" not in link and not (page.parent / link).exists():
                raise ValueError(f"{page}: {link}")

# 独立复算方法页的合成输入
for sign in (-1, 1):
    b0, b1 = -2 * sign, 3 * sign
    t = 5.480 - b0 / (b1 - b0) * (5.520 - 5.480)
    for length, expected in [(2.5, 36), (3, 43.2)]:
        v1 = 3.6 * length / (t - 5.246)
        if not isclose(v1, expected):
            raise ValueError("双参考点过线算例复算失败")

from math import dist

def ground(x, y):
    w = 100 - y
    return x / w, y / w

pixels = [(0, 0), (400, 0), (100, 75), (0, 75), (100, 50)]
if [ground(*p) for p in pixels] != [(0, 0), (4, 0), (4, 3), (0, 3), (2, 1)]:
    raise ValueError("单应矩阵检核失败")
track = [ground(x, 50) for x in (50, 100, 150)]
length = sum(dist(a, b) for a, b in zip(track, track[1:]))
if not isclose(3.6 * length / (1.2 - 1), 36):
    raise ValueError("地面轨迹算例复算失败")

for filename in sys.argv[1:]:
    lines = header(Path(filename))
    for i, size in [(1, 64), (2, 32)]:
        value = lines[i].split("：", 1)[1]
        if not re.fullmatch("[0-9A-F]{%d}" % size, value):
            raise ValueError(f"{keys[i]} 格式错误")
print("OK")
