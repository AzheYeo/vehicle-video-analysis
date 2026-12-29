"""核对 Skill 1 和 Skill 2 交付物，可额外传入 写回前的主表备份。"""
import argparse
import csv
from math import isfinite
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.reader(stream, strict=True))


def check(folder, exported=None):
    fields = read(ROOT / "templates/frames.csv")[0]
    header, *rows = read(folder / "逐帧数据.csv")
    if header != fields or not rows or any(len(r) != len(fields) for r in rows):
        raise ValueError("逐帧表格式错误")
    if exported and [r[:15] for r in rows] != verify_export(exported, fields):
        raise ValueError("HTML 导出改变了帧序或前 15 列")
    first = int(rows[0][0])
    if first < 1:
        raise ValueError("全局帧号从 1 开始")
    for i, r in enumerate(rows, first):
        if int(r[0]) != i:
            raise ValueError(f"帧号错位 #{i}")
        path = Path(r[13])
        if (path.is_absolute() or path.parent != Path("frames")
                or path.stem != f"frame_{i:0{len(rows[-1][0])}d}"
                or path.suffix != ".png" or not (folder / path).is_file()):
            raise ValueError(f"原帧路径错误 #{i}")
        count, ratio, mad = r[54], r[8], r[55]
        if r[53] == "未执行" and any((count, ratio, mad)):
            raise ValueError(f"未执行但存在倍率数据 #{i}")
        if bool(ratio) != bool(mad) or (count and int(count) < 0):
            raise ValueError(f"倍率明细不完整 #{i}")
        if ratio and (int(count or 0) < 5 or not isfinite(float(ratio))
                      or not isfinite(float(mad)) or float(mad) < 0):
            raise ValueError(f"无效统计 #{i}")
        if r[41] and not 0 <= float(r[41]) < 1:
            raise ValueError(f"插值比例越界 #{i}")
        if r[24] == "双参考点过线法" and r[17] and not (float(r[25]) > 0 and float(r[16]) > 0):
            raise ValueError(f"测速依据缺失 #{i}")
    return len(rows)


def verify_export(path, fields):
    header, *rows = read(path)
    if header != fields or any(len(r) != len(fields) for r in rows):
        raise ValueError("导出表格式错误")
    return [r[:15] for r in rows]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("exported", type=Path, nargs="?")
    args = parser.parse_args()
    print("OK", check(args.folder, args.exported))
