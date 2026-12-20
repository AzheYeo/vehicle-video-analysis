"""Bidirectional propagation of two explicitly selected landmarks."""

import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

from .common import check, digest, fmt, save, validate, write


def follow(previous, current, p, limit, window):
    import cv2

    opts = {"winSize": (window, window), "maxLevel": 3}
    q, ok, _ = cv2.calcOpticalFlowPyrLK(previous, current, p, None, **opts)
    reverse, back, _ = cv2.calcOpticalFlowPyrLK(current, previous, q, None, **opts)
    error = np.linalg.norm(reverse - p, axis=1)
    good = (ok.ravel() == 1) & (back.ravel() == 1) & (error <= limit)
    valid = np.all((q >= 0) & (q < np.array(current.shape[::-1])), axis=1)
    return q, error, good & valid


def track(a):
    import cv2

    root = a.root
    rows = validate(root)
    ids = [int(r["帧序号"]) for r in rows]
    check(a.anchor in ids and len(rows) > 1, "锚帧应位于至少两帧的提取区间内")
    check(
        a.window >= 5 and a.window % 2 == 1 and a.fb > 0,
        "窗口须为奇数且至少 5，误差上限须为正",
    )
    start = ids.index(a.anchor)

    def gray(i):
        with Image.open(root / rows[i]["图片文件"]) as im:
            return np.asarray(im.convert("L"))

    initial = gray(start)
    seed = np.array(a.xy, np.float32).reshape(2, 2)
    check(
        np.all((seed >= 0) & (seed < np.array(initial.shape[::-1])))
        and np.linalg.norm(seed[0] - seed[1]) > 0,
        "两点必须不同且位于画面内",
    )
    positions = np.full((len(rows), 2, 2), np.nan)
    positions[start] = seed
    logs = []
    for direction in (1, -1):
        previous, p = initial, seed
        for i in range(
            start + direction, len(rows) if direction == 1 else -1, direction
        ):
            current = gray(i)
            q, error, ok = follow(previous, current, p, a.fb, a.window)
            logs.append(
                {
                    "frame": ids[i],
                    "direction": direction,
                    "fb_a": fmt(error[0]),
                    "fb_b": fmt(error[1]),
                    "valid_a": int(ok[0]),
                    "valid_b": int(ok[1]),
                }
            )
            if not ok.all():
                break
            positions[i] = q
            previous, p = current, q
    data = [
        dict(
            zip(
                ["frame", "ax", "ay", "bx", "by"],
                [k, *map(fmt, p.ravel())],
                strict=True,
            )
        )
        for k, p in zip(ids, positions)
    ]
    valid = np.isfinite(positions).all(axis=(1, 2))
    parent = root / "sources" / "tracking"
    parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=parent) as tmp:
        work = Path(tmp) / "data"
        work.mkdir()
        write(work / "points.csv", data)
        write(work / "quality.csv", logs)
        save(
            work / "run.json",
            {
                "args": sys.argv,
                "opencv": cv2.__version__,
                "manifest": digest(root / "sources/extraction/manifest.json"),
                "valid": int(valid.sum()),
                "total": len(rows),
            },
        )
        dest = parent / f"run-{len(list(parent.glob('run-*'))) + 1}"
        work.rename(dest)
    print(dest / "points.csv", f"{valid.sum()}/{len(rows)}")
    if not valid.all():
        print("跟踪中断，缺失坐标已留空。不可用于整段速度计算。")
