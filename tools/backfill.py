"""Merge stage-specific columns into a new per-frame CSV."""
import argparse
import csv
from pathlib import Path

FIELDS = (Path(__file__).resolve().parents[1] / "templates/frames.csv").read_text(
    encoding="utf-8-sig").strip().split(",")
COLUMNS = {"continuity": (6, 8, 9, 10, 11, 13, 15, 54, 55, 56, 57), "speed": (16, 17, 18, *range(24, 47), *range(58, 64))}


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f, strict=True)
        names = next(reader, [])
        if not names or names[0] != FIELDS[0] or len(names) != len(set(names)):
            raise ValueError("表头缺失或重复")
        rows = {}
        for row in reader:
            if len(row) != len(names) or not row[0].isascii() or not row[0].isdigit():
                raise ValueError(f"第 {reader.line_num} 行格式错误")
            key = int(row[0])
            if key < 1 or key in rows:
                raise ValueError(f"无效或重复帧号 {key}")
            rows[key] = row
        if not rows:
            raise ValueError("无数据行")
        return names, rows


def merge(stage, source, patch, output):
    header, rows = read(source)
    fields, updates = read(patch)
    allowed = {FIELDS[i - 1] for i in COLUMNS[stage]}
    if header != FIELDS or list(rows) != sorted(rows):
        raise ValueError("主表字段或帧顺序错误")
    if len(fields) < 2 or not set(fields[1:]) <= allowed:
        raise ValueError("修订字段不属于当前阶段")
    if not updates.keys() <= rows.keys():
        raise ValueError("修订帧超出主表")
    for key, update in updates.items():
        for name, value in zip(fields[1:], update[1:]):
            index = header.index(name)
            old = rows[key][index]
            if 30 <= index <= 33 and old and old != value:
                raise ValueError("禁止改写初始标点")
            if index == 14 and old:
                if not value or value in old.split("；"):
                    continue
                value = old + "；" + value
            rows[key][index] = value
    with output.open("x", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows.values())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=COLUMNS)
    for arg in ("source", "patch", "output"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    merge(args.stage, args.source, args.patch, args.output)
