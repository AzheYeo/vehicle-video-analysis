"""核对 Skill 1 和 Skill 2 交付物，可额外传入 HTML 导出的 CSV。"""
import argparse
import csv
from math import isclose, isfinite
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.reader(stream, strict=True))


def check(folder, exported=None):
    fields = read(ROOT / "templates/frames.csv")[0]
    header, *rows = read(folder / "逐帧数据.csv")
    if header != fields or not rows or any(len(r) != 18 for r in rows):
        raise ValueError("逐帧表格式错误")
    keys, *detail = read(folder / "sources/PTS运动倍率.csv")
    if keys != ["到达帧", "有效点数", "中位倍率", "MAD"] or len(rows) != len(detail):
        raise ValueError("倍率表头或范围错误")
    if exported and [r[:15] for r in rows] != verify_export(exported, fields):
        raise ValueError("HTML 导出改变了帧序或前 15 列")
    first = int(rows[0][0])
    if first < 1:
        raise ValueError("全局帧号从 1 开始")
    errors = []
    for i, (r, item) in enumerate(zip(rows, detail), first):
        if len(item) != 4 or int(r[0]) != i or int(item[0]) != i:
            raise ValueError(f"帧号或明细错位 #{i}")
        path = Path(r[13])
        if (path.is_absolute() or path.parent != Path("frames")
                or path.stem != f"frame_{i:0{len(rows[-1][0])}d}"
                or path.suffix != ".png" or not (folder / path).is_file()):
            raise ValueError(f"原帧路径错误 #{i}")
        _, count, ratio, mad = item
        if bool(ratio) != bool(mad) or (count and int(count) < 0):
            raise ValueError(f"倍率明细不完整 #{i}")
        if ratio and (int(count or 0) < 5 or not isfinite(float(ratio))
                      or not isfinite(float(mad)) or float(mad) < 0):
            raise ValueError(f"无效统计 #{i}")
        if bool(ratio) != bool(r[8]) or (ratio and not isclose(
                float(ratio), float(r[8]), abs_tol=0.00005)):
            errors.append(i)
    if errors:
        raise ValueError(f"主表第 9 列与倍率明细不一致，共 {len(errors)} 帧，首帧 #{errors[0]}")
    return len(rows)


def verify_export(path, fields):
    header, *rows = read(path)
    if header != fields or any(len(r) != 18 for r in rows):
        raise ValueError("导出表格式错误")
    return [r[:15] for r in rows]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("exported", type=Path, nargs="?")
    args = parser.parse_args()
    print("OK", check(args.folder, args.exported))
