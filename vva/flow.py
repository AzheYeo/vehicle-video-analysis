"""Short overlapping feature tracks. Never concatenate displacements across ROIs."""

import json
from functools import lru_cache

import numpy as np
from PIL import Image

from .common import check, fmt, save, write


def aggregate(entries, spread):
    if not entries:
        return np.nan, "", "无可靠运动"
    values = np.array([v for _, v in entries])
    mid = np.median(values)
    agree = np.abs(values - mid) <= spread / 2
    if agree.sum() * 2 <= len(values):
        return np.nan, "", "区域冲突"
    return (
        np.median(values[agree]),
        "|".join(name for (name, _), ok in zip(entries, agree) if ok),
        "有效",
    )


def measure(a, rows, out):
    import cv2

    from .track import follow

    @lru_cache(maxsize=5)
    def frame(i):
        with Image.open(a.root / rows[i]["图片文件"]) as img:
            return np.array(img.convert("L"))

    h, w = frame(0).shape
    mode = "指定车辆" if a.targets else "固定区域" if a.roi else "自动分区"
    spec = json.loads(a.targets.read_text(encoding="utf-8-sig")) if a.targets else {}
    if a.targets:
        check(isinstance(spec, dict) and spec, "请输入逐帧目标框")
    grid = {
        f"R{r + 1}{c + 1}": [
            c * w // 4,
            r * h // 3,
            (c + 1) * w // 4 - c * w // 4,
            (r + 1) * h // 3 - r * h // 3,
        ]
        for r in range(3)
        for c in range(4)
    }
    if a.roi:
        grid = {f"ROI{i + 1}": b for i, b in enumerate(a.roi)}

    def box(b):
        x, y, bw, bh = b
        check(
            all(type(k) is int for k in b)
            and min(x, y) >= 0
            and min(bw, bh) > 0
            and x + bw <= w
            and y + bh <= h,
            "区域越界",
        )
        return x, y, x + bw, y + bh

    excluded = [box(b) for b in a.exclude]

    def boxes(i):
        return spec.get(rows[i]["帧序号"], {}) if a.targets else grid

    save(
        out / "flow.json",
        {
            "mode": mode,
            "opencv": cv2.__version__,
            "regions": spec if a.targets else grid,
            "excluded_xyxy": excluded,
        },
    )

    def allowed(xy):
        ok = np.isfinite(xy).all(axis=1)
        for left, top, right, bottom in excluded:
            ok &= ~(
                (xy[:, 0] >= left)
                & (xy[:, 0] < right)
                & (xy[:, 1] >= top)
                & (xy[:, 1] < bottom)
            )
        return ok

    records = []
    results = [(np.nan, "", "首帧")]
    for i in range(1, len(rows)):
        groups = []
        for name, b in boxes(i - 1).items():
            if name not in boxes(i):
                continue
            l, t, r, d = box(b)
            z = cv2.goodFeaturesToTrack(frame(i - 1)[t:d, l:r], 80, 0.012, 5)
            if z is not None:
                groups.append((name, z.reshape(-1, 2) + np.float32([l, t])))
        if not groups:
            results.append(aggregate([], a.spread))
            continue
        p = np.concatenate([z for _, z in groups])
        q, fb, ok = follow(frame(i - 1), frame(i), p, a.fb, 21)
        ok &= allowed(p) & allowed(q)
        v = q - p
        mag = np.linalg.norm(v, axis=1)
        ok &= mag >= a.floor
        refs = []
        for k, j, xy, sign in [(i - 1, i - 2, p, -1), (i, i + 1, q, 1)]:
            if not 0 <= j < len(rows):
                continue
            dest, _, valid = follow(frame(k), frame(j), xy, a.fb, 21)
            adj = (dest - xy) * sign
            length = np.linalg.norm(adj, axis=1)
            valid &= (
                allowed(dest)
                & (length >= a.floor)
                & ((adj * v).sum(axis=1) >= 0.85 * mag * length)
            )
            refs.append((j, dest, np.where(valid, length, np.nan)))
        entries = []
        start = 0
        for name, z in groups:
            sl = slice(start, start + len(z))
            start += len(z)

            def inside(points, j, z=z, name=name):
                if not a.targets:
                    return np.ones(len(z), bool)
                if name not in boxes(j):
                    return np.zeros(len(z), bool)
                x, y, x2, y2 = box(boxes(j)[name])
                return (
                    (points[:, 0] >= x)
                    & (points[:, 0] < x2)
                    & (points[:, 1] >= y)
                    & (points[:, 1] < y2)
                )

            good = ok[sl] & inside(q[sl], i)
            scale = mag[sl].copy()
            supported = np.zeros(len(z), bool)
            for j, dest, length in refs:
                use = np.isfinite(length[sl]) & inside(dest[sl], j)
                supported |= use
                scale[use] = np.minimum(scale[use], length[sl][use])
            good &= supported
            ratios = mag[sl][good] / scale[good]
            median = np.median(ratios) if len(ratios) else np.nan
            keep = np.abs(ratios - median) <= a.spread
            value = np.nan
            if keep.sum() >= 5 and keep.sum() >= 0.65 * len(ratios):
                value = np.median(ratios[keep])
                entries.append((name, value))
            records.append(
                {
                    "frame": rows[i]["帧序号"],
                    "region": name,
                    "detected": len(z),
                    "valid": len(ratios),
                    "inliers": int(keep.sum()),
                    "fb": fmt(np.median(fb[sl][good])) if good.any() else "",
                    "ratio": fmt(value),
                    "samples": "|".join(
                        f"{x:.5f}/{y:.5f}" for x, y in zip(mag[sl][good], scale[good])
                    ),
                }
            )
        results.append(aggregate(entries, a.spread))
    write(out / "regions.csv", records or [{"frame": "", "region": "无可用角点"}])
    by_frame = {}
    for record in records:
        if record["ratio"] != "":
            by_frame.setdefault(int(record["frame"]), {})[record["region"]] = float(
                record["ratio"]
            )
    confirmed = set()
    for k, group in by_frame.items():
        for name, value in group.items():
            if value >= a.peak and all(
                value - by_frame.get(j, {}).get(name, np.inf) >= a.prominence
                for j in (k - 1, k + 1)
            ):
                confirmed.add((k, name))
    return mode, results, confirmed
