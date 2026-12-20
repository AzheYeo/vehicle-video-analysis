"""Delivery contract and shared I/O."""

import csv
import hashlib
import json
import os
import platform
import shutil
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

import matplotlib
import numpy as np
from PIL import Image

matplotlib.use("Agg")
from matplotlib import font_manager, ticker
from matplotlib import pyplot as plt

FIELDS = [
    "帧序号",
    "PTS时间_s",
    "相邻PTS差_s",
    "OSD时间",
    "OSD秒间帧序号",
    "修正后OSD秒间帧序号",
    "帧类型",
    "运动异常备注",
    "运动不连续倍率",
    "时间间隔倍率",
    "推定帧间隔增量",
    "相邻画面完全一致",
    "采用目标",
    "图片文件",
    "备注",
    "中点像素速度_px_s",
    "通过时间差_s",
    "平均速度_kmh",
]
TABLE = "逐帧数据.csv"
FIG = {"continuity": "运动连续性分析.png", "motion": "车辆运动状态分析.png"}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(p, rows, fields=None):
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields or rows[0].keys())
        w.writeheader()
        w.writerows(rows)


def save(p, x):
    p.write_text(
        json.dumps(x, ensure_ascii=False, indent=2, allow_nan=False, default=str),
        encoding="utf8",
    )


def digest(p, alg="sha256"):
    h = hashlib.new(alg)
    with open(p, "rb") as f:
        for block in iter(lambda: f.read(1048576), b""):
            h.update(block)
    return h.hexdigest().upper()


def pixels(p):
    with Image.open(p) as img:
        return hashlib.sha256(img.convert("RGB").tobytes()).hexdigest()


def fmt(n):
    return f"{n:.9f}".rstrip("0").rstrip(".") if np.isfinite(n) else ""


def coords(src, folder, rows):
    metadata = Path(src).with_name("run.json")
    if metadata.exists():
        record = json.loads(metadata.read_text(encoding="utf8"))
        if "points_hash" in record:
            check(record["points_hash"] == digest(src), "标注坐标已改变，请重新导入")
        if "manifest" in record:
            check(
                record["manifest"]
                == digest(folder.parent / "extraction/manifest.json"),
                "轨迹与本次提取不匹配",
            )
    shutil.copyfile(src, folder / "points.csv")
    out = np.full((len(rows), 2, 2), np.nan)
    ids = {int(r["帧序号"]): j for j, r in enumerate(rows)}
    used = set()
    for r in read(folder / "points.csv"):
        k = int(r["frame"])
        check(k not in used, "坐标帧号重复")
        used.add(k)
        if k in ids:
            out[ids[k]] = np.array(
                [float(r[c]) if r[c] else np.nan for c in ["ax", "ay", "bx", "by"]]
            ).reshape(2, 2)
    check(np.isfinite(out).any(), "无对应坐标")
    with Image.open(folder.parent.parent / rows[0]["图片文件"]) as img:
        check(
            np.all(np.isnan(out) | ((out >= 0) & (out < np.array(img.size)))),
            "坐标超出解码画面",
        )
    return out


def plot_setup():
    for name in [
        "Noto Sans CJK SC",
        "Noto Sans CJK JP",
        "Microsoft YaHei",
        "PingFang SC",
        "SimHei",
        "Source Han Sans SC",
    ]:
        if any(f.name == name for f in font_manager.fontManager.ttflist):
            plt.rcParams["font.family"] = name
            break
    else:
        raise ValueError("请安装中文字体，例如 Noto Sans CJK")
    plt.rcParams.update(
        {
            "axes.spines.right": False,
            "axes.spines.top": False,
            "axes.unicode_minus": False,
            "font.size": 11,
            "axes.labelcolor": "#274359",
        }
    )


def style(ax):
    ax.grid(axis="y", alpha=0.2)
    ax.xaxis.set_major_locator(ticker.MaxNLocator(nbins=12, integer=True))


def validate(root):
    rows = read(root / TABLE)
    folder = root / "sources/extraction"
    meta = json.loads((folder / "manifest.json").read_text(encoding="utf8"))
    base = read(folder / TABLE)
    check(digest(folder / TABLE) == meta["base_hash"], "基础数据被更改")
    check(rows and len(rows) == len(base) == len(meta["images"]), "数量不一致")
    check(
        {x.name for x in root.iterdir()}
        <= {"sources", "frames", "info.txt", TABLE, *FIG.values()},
        "一级目录有额外文件",
    )
    check((root / "info.txt").is_file(), "缺少 info.txt")
    check(len(list((root / "frames").iterdir())) == len(rows), "帧图片数量错误")
    for file in FIG.values():
        if (root / file).exists():
            with Image.open(root / file) as img:
                img.verify()

    for i, (r, b) in enumerate(zip(rows, base)):
        check(
            list(r) == FIELDS
            and all(r[FIELDS[j]] == b[FIELDS[j]] for j in [0, 1, 2, 3, 4, 6, 11, 13]),
            "列结构或基础字段改变",
        )
        check(
            int(r["帧序号"]) == meta["start"] + i
            and pixels(root / r["图片文件"]) == meta["images"][i],
            f"帧图或帧号不匹配 {i}",
        )
        inc = int(r[FIELDS[10]])
        check(inc >= 1, "无效增量")
        if r[FIELDS[4]]:
            expected = int(r[FIELDS[4]])
            if i and rows[i - 1][FIELDS[5]] and r[FIELDS[3]] == rows[i - 1][FIELDS[3]]:
                expected = int(rows[i - 1][FIELDS[5]]) + inc
            check(int(r[FIELDS[5]]) == expected, "修正序号不一致")
    return rows


@contextmanager
def stage(root, name):
    root = Path(root).resolve()
    rows = validate(root)
    plot_setup()
    with tempfile.TemporaryDirectory(dir=root / "sources") as tmp:
        work = Path(tmp)
        yield rows, work
        write(work / TABLE, rows, FIELDS)
        source = root / "sources" / name
        info = (root / "sources/extraction/summary.txt").read_text(encoding="utf8")
        for key in FIG:
            p = (work if name == key else root / "sources" / key) / "summary.txt"
            if p.exists():
                info += "\n\n" + p.read_text(encoding="utf8")
        (work / "info.txt").write_text(info, encoding="utf8")
        save(
            work / "run.json",
            {
                "args": sys.argv,
                "python": platform.python_version(),
                "numpy": np.__version__,
                "matplotlib": matplotlib.__version__,
                "input": digest(root / TABLE),
            },
        )
        targets = [TABLE, "info.txt", FIG[name]]
        backup = work / "backup"
        backup.mkdir()
        for t in targets:
            if (root / t).exists():
                shutil.copy2(root / t, backup / t)
        try:
            for t in targets:
                if (work / t).exists():
                    os.replace(work / t, root / t)
                else:
                    (root / t).unlink(missing_ok=True)
            validate(root)
            save(
                work / "validation.json",
                {"rows": len(rows), "sha256": digest(root / TABLE)},
            )
            source.mkdir(exist_ok=True)
            run = source / str(len(list(source.glob("run-*"))) + 1)
            run = run.with_name("run-" + run.name)
            run.mkdir()
            for p in work.iterdir():
                if p != backup:
                    shutil.copy2(p, run / p.name)
            shutil.copy2(run / "summary.txt", source / "summary.txt")
        except BaseException:
            for t in targets:
                if (backup / t).exists():
                    os.replace(backup / t, root / t)
                else:
                    (root / t).unlink(missing_ok=True)
            raise


def camera(root):
    return json.loads(
        (root / "sources/extraction/manifest.json").read_text(encoding="utf8")
    ).get("camera", "unknown")
