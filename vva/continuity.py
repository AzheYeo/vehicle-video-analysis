"""Separate adjacent-image measurements from presentation intervals."""

import numpy as np
from PIL import Image

from .common import FIELDS as F
from .common import FIG, check, coords, fmt, plt, save, stage, style, write


def lk(root, rows, box, limit, work):
    import cv2

    x, y, w, h = box
    check(min(x, y) >= 0 and min(w, h) > 0, "目标框无效")
    previous = None
    measurements = []
    for r in rows:
        with Image.open(root / r["图片文件"]) as image:
            gray = np.array(image.convert("L"))
        dx = dy = err = np.nan
        count = 0
        if previous is not None:
            mask = np.zeros_like(gray)
            u, v = round(x), round(y)
            mask[max(0, v) : max(0, v + h), max(0, u) : max(0, u + w)] = 255
            p = cv2.goodFeaturesToTrack(previous, 150, 0.01, 4, mask=mask)
            if p is not None:
                q, s, _ = cv2.calcOpticalFlowPyrLK(previous, gray, p, None)
                back, t, _ = cv2.calcOpticalFlowPyrLK(gray, previous, q, None)
                fb = np.linalg.norm(back - p, axis=2).ravel()
                valid = (s.ravel() == 1) & (t.ravel() == 1) & (fb <= limit)
                d = (q - p)[:, 0][valid]
                if len(d):
                    med = np.median(d, axis=0)
                    good = np.linalg.norm(d - med, axis=1) <= max(
                        1, 0.25 * np.linalg.norm(med)
                    )
                    count = int(good.sum())
                    if count >= 8 and count >= 0.6 * len(p):
                        dx, dy = np.median(d[good], axis=0)
                        err = np.median(fb[valid][good])
                        x += float(dx)
                        y += float(dy)
            if not np.isfinite(dx):
                # Never resume on a stale ROI after losing identity.
                measurements.extend(
                    [(np.nan, np.nan, 0, np.nan, x, y)]
                    * (len(rows) - len(measurements))
                )
                break
        measurements.append((dx, dy, count, err, x, y))
        previous = gray
    save(
        work / "lk.json",
        {
            "opencv": cv2.__version__,
            "columns": ["dx", "dy", "count", "fb", "x", "y"],
            "values": [[fmt(t) for t in r] for r in measurements],
        },
    )
    return np.array(measurements)[:, :2, None].transpose(0, 2, 1)


def continuity(a):
    from .common import camera

    root = a.root
    moving = camera(root) != "fixed"
    check(not (moving and a.correct), "移动或未知机位禁止用原始像移峰修正序号")
    with stage(root, "continuity") as (rows, out):
        ids = np.array([int(r[F[0]]) for r in rows])
        n = len(rows)
        check(
            n >= 3
            and a.window >= 1
            and a.floor > 0
            and a.peak > 0
            and a.prominence > 0
            and a.time_peak > 0
            and a.fb > 0
            and a.tolerance >= 0
            and a.spread >= 0
            and (a.interval is None or a.interval > 0),
            "至少三帧，门槛需为正",
        )
        flow = None
        check(
            not (a.exclude and (a.points or a.box)),
            "排除区仅适用于自动分区、固定区域和逐帧目标框",
        )
        if a.points:
            p = coords(a.points, out, rows)
            vec = np.diff(p, axis=0, prepend=np.full_like(p[:1], np.nan))
        elif a.box:
            vec = lk(root, rows, a.box, a.fb, out)
        else:
            from .flow import measure

            check(a.reference is None, "指定参照帧需使用 --points 或 --box")
            a.target, flow, confirmed = measure(a, rows, out)
            vec = np.empty((n, 0, 2))
        # Use a local direction for each point. Suppress reversals and transverse drift.
        distances = np.full(vec.shape[:2], np.nan)
        for i in range(1, n):
            local = vec[max(1, i - a.window) : i + a.window + 1]
            for z in range(vec.shape[1]):
                values = local[:, z]
                values = values[np.isfinite(values).all(axis=1)]
                if len(values):
                    axis = np.median(values, axis=0)
                    norm = np.linalg.norm(axis)
                    if norm > 0:
                        along = float(vec[i, z] @ (axis / norm))
                        if along >= 0.85 * np.linalg.norm(vec[i, z]):
                            distances[i, z] = along

        dt = np.array([float(r[F[2]] or "nan") for r in rows])
        dt[0] = np.nan
        positive = dt[dt > 0]
        ref = a.interval or (np.median(positive) if len(positive) else np.nan)
        times = dt / ref
        ratios = np.full(n, np.nan)
        trace = []
        for i, r in enumerate(rows):
            region = slice(max(1, i - a.window), i + a.window + 1)
            chunk = distances[region]
            valid = np.all(np.isfinite(chunk) & (chunk >= a.floor), axis=1)
            baseline = np.full(vec.shape[1], np.nan)
            if valid.sum() >= 2:
                baseline = chunk[valid].min(axis=0)
            if a.reference is not None:
                check(ids[0] < a.reference <= ids[-1], "参照到达帧不在区间内")
                baseline = distances[a.reference - ids[0]]
                check(np.all(np.isfinite(baseline) & (baseline >= a.floor)), "无效参照")
            relative = distances[i] / baseline
            if (
                flow is None
                and np.all(distances[i] >= a.floor)
                and np.isfinite(relative).all()
                and np.ptp(relative) <= a.spread
            ):
                ratios[i] = np.median(relative)
            if flow:
                ratios[i] = flow[i][0]
            trace.append(
                {
                    "frame": ids[i],
                    "dx": "|".join(map(fmt, vec[i, :, 0])),
                    "dy": "|".join(map(fmt, vec[i, :, 1])),
                    "distance": "|".join(map(fmt, distances[i])),
                    "baseline": "|".join(map(fmt, baseline)),
                    "ratio": fmt(ratios[i]),
                    "delta": fmt(dt[i]),
                    "time_ratio": fmt(times[i]),
                }
            )
        peaks = []
        longs = []
        offset = 0
        for i, r in enumerate(rows):
            value = ratios[i]
            prominence = (
                value - np.maximum(ratios[i - 1], ratios[i + 1])
                if 0 < i < n - 1
                else np.nan
            )
            peak = value >= a.peak and prominence >= a.prominence
            if flow and peak:
                # Require a common region across the three compared pairs.
                peak = bool(
                    {
                        name
                        for name in flow[i][1].split("|")
                        if (int(ids[i]), name) in confirmed
                    }
                    & set(flow[i - 1][1].split("|"))
                    & set(flow[i + 1][1].split("|"))
                )
            long = times[i] >= a.time_peak
            if long:
                longs.append(int(ids[i]))
            k = 1
            if peak:
                peaks.append(int(ids[i]))
                if a.correct and abs(value - round(value)) <= a.tolerance:
                    k = max(1, round(value))
            if not i or r[F[3]] != rows[i - 1][F[3]]:
                offset = 0
            elif r[F[4]]:
                offset += k - 1
            r[F[5]] = str(int(r[F[4]]) + offset) if r[F[4]] else ""
            r[F[7]] = f"运动峰 {value:.2f} 倍" if peak else ""
            r[F[8]] = fmt(value)
            r[F[9]] = fmt(times[i])
            r[F[10]] = str(k)
            r[F[12]] = flow[i][1] if flow else (a.target if i else "")
            r[F[14]] = "；".join(
                x
                for x in [
                    "PTS 延长" if long else "",
                    flow[i][2]
                    if flow and i and not np.isfinite(value)
                    else "运动不可评价"
                    if i and not np.isfinite(value)
                    else "",
                ]
                if x
            )
            trace[i].update(
                targets=r[F[12]],
                prominence=fmt(prominence),
                peak=int(peak),
                increment=k,
                quality="已修正"
                if k > 1
                else (
                    "候选"
                    if peak
                    else ("未见峰" if np.isfinite(prominence) else "默认连续，未判峰")
                ),
            )
        write(out / "pairs.csv", trace)
        summary = [
            "运动连续性",
            f"运动峰到达帧（{len(peaks)}） {peaks[:20]}",
            f"PTS 延长（{len(longs)}） {longs[:20]}",
            f"有效倍率 {np.isfinite(ratios).sum()}/{n - 1}，仅对双侧可评价点判峰。",
        ]
        if moving:
            summary.append("图像相对运动受机位平移、旋转及视差影响，峰值仅供定位。")
        if a.period:
            check(a.period >= 2, "周期至少 2")
            hist = np.bincount(
                np.array(peaks, dtype=int) % a.period, minlength=a.period
            )
            save(
                out / "period.json",
                {
                    "period": a.period,
                    "gaps": np.diff(peaks).tolist(),
                    "phase_counts": hist.tolist(),
                },
            )
            summary.append(f"指定周期 {a.period}，各余数的峰数 {hist.tolist()}")
        (out / "summary.txt").write_text("\n".join(summary), encoding="utf8")
        fig, (top, bottom) = plt.subplots(
            2, 1, sharex=True, figsize=(12, 6), layout="constrained"
        )
        for ax, values, y, title, base, marks in [
            (top, ratios, "位移倍率", "画面运动跨度", 1, peaks),
            (bottom, 1000 * dt, "相邻 PTS 差（ms）", "展示时间间隔", ref * 1000, longs),
        ]:
            style(ax)
            ax.set(title=title, ylabel=y)
            ax.plot(ids, values, ".-", color="#16677D")
            if np.isfinite(base):
                ax.axhline(base, ls="--", color="#899FA8")
            if not np.isfinite(values).any():
                ax.text(0.5, 0.6, "无有效测量", transform=ax.transAxes, ha="center")
            for j, k in enumerate(marks):
                point = (k, values[k - ids[0]])
                ax.scatter(*point, c="#D94624", zorder=3)
                if j < 16:
                    ax.annotate(
                        str(k),
                        point,
                        xytext=(0, 6),
                        textcoords="offset points",
                        ha="center",
                        color="#BC3419",
                    )
            ax.margins(y=0.28)
        bottom.set_xlabel("全局到达帧号")
        fig.suptitle(
            a.target + (" · 相对像移与展示时间" if moving else " · 运动连续性分析"),
            fontweight="bold",
        )
        fig.savefig(out / FIG["continuity"], dpi=180)
        plt.close(fig)
