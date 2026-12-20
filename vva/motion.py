"""Time of passage on a common projected line, without assuming constant speed."""

import numpy as np
from PIL import Image

from .common import FIELDS as F
from .common import FIG, check, coords, fmt, plt, save, stage, write


def fit(points):
    origin = points.mean(axis=0)
    _, _, vt = np.linalg.svd(points - origin, full_matrices=False)
    axis = vt[0]
    return origin, axis, (points - origin) @ vt[1]


def match(p, t, limit):
    check(
        len(p) >= 3
        and np.isfinite(p).all()
        and np.isfinite(t).all()
        and np.all(np.diff(t) > 0),
        "坐标或时间不连续，请按完整单向片段分析",
    )
    origin, u, residual = fit(p.reshape(-1, 2))
    if (p[-1, 0] - p[0, 0]) @ u < 0:
        u = -u
    a, b = ((p - origin) @ u).T
    axes = [fit(p[:, j])[1] for j in range(2)]
    angle = np.degrees(np.arccos(np.clip(abs(axes[0] @ axes[1]), 0, 1)))
    check(
        abs(residual).max() <= limit
        and np.all(a > b)
        and np.all(np.diff(a) > 0)
        and np.all(np.diff(b) > 0),
        "不能确认同向共线平移或存在停顿，停止拟合",
    )
    results = []
    j = 0
    for i, x in enumerate(a):
        while j < len(b) and b[j] < x - 1e-8:
            j += 1
        if j == len(b):
            break
        if abs(b[j] - x) <= 1e-8:
            left = j
            f = 0.0
        else:
            left = j - 1
            f = (x - b[left]) / (b[j] - b[left])
        end = t[left] + f * (t[j] - t[left])
        error = np.linalg.norm(p[i, 0] - ((1 - f) * p[left, 1] + f * p[j, 1]))
        if end > t[i] and error <= limit:
            results.append((i, left, j, f, end, error))
    return results, {
        "origin": origin.tolist(),
        "axis": u.tolist(),
        "max_error_px": float(abs(residual).max()),
        "angle_deg": float(angle),
        "projected_a": a.tolist(),
        "projected_b": b.tolist(),
    }


def motion(a):
    from .common import camera
    from .road import analyze

    with stage(a.root, "motion") as (rows, out):
        if a.gates:
            from .road import gates

            return gates(a, rows, out)
        if a.road or camera(a.root) != "fixed":
            return analyze(a, rows, out)
        check(a.points, "需要 --points")
        p = coords(a.points, out, rows)
        check(
            a.limit > 0
            and (
                a.length is None
                or (np.isfinite(a.length) and a.length > 0 and a.verified_pts)
            ),
            "实际速度需正间距（米）及已核实 PTS",
        )
        ids = np.array([int(r[F[0]]) for r in rows])
        t = (
            np.array([float(r[F[1]] or "nan") for r in rows])
            if a.verified_pts
            else ids.astype(float)
        )
        from .selection import draw, trajectory

        trajectory(rows, p, out)
        center = p.mean(axis=1)
        for r in rows:
            for k in F[15:]:
                r[k] = ""
        try:
            matches, model = match(p, t, a.limit)
        except ValueError as exc:
            if (
                len(rows) > 1
                and np.isfinite(center).any()
                and np.isfinite(t).all()
                and np.all(np.diff(t) > 0)
            ):
                from .road import relative

                return relative(a, rows, out, p, t, str(exc))
            (out / "summary.txt").write_text(
                f"车辆运动状态\n{exc}。无图。", encoding="utf8"
            )
            return
        save(out / "model.json", model)
        pixel = np.linalg.norm(np.diff(center, axis=0), axis=1) / np.diff(t)
        if a.verified_pts:
            for r, v in zip(rows[1:], pixel):
                r[F[15]] = fmt(v)
        details = []
        speed = []
        tm = []
        pos = []
        arrows = []
        for i, l, j, f, end, err in matches:
            dt = end - t[i]
            mid = (end + t[i]) / 2
            kmh = 3.6 * a.length / dt if a.length else np.nan
            if a.verified_pts:
                rows[i][F[16]] = fmt(dt)
            rows[i][F[17]] = fmt(kmh)
            details.append(
                {
                    "frame": ids[i],
                    "left": ids[l],
                    "right": ids[j],
                    "fraction": fmt(f),
                    "start": fmt(t[i]),
                    "end": fmt(end),
                    "mid": fmt(mid),
                    "residual_px": fmt(err),
                    "span": fmt(dt),
                    "kmh": fmt(kmh),
                }
            )
            if a.length:
                tm.append(mid)
                speed.append(kmh)
                pos.append([np.interp(mid, t, c) for c in center.T])
                arrows.append(center[i + 1] - center[i])
        if details:
            write(out / "passages.csv", details)
        if a.length and not speed:
            (out / "summary.txt").write_text(
                "车辆运动状态\n无合格共同位置，未计算实际速度。", encoding="utf8"
            )
            return
        if not a.length:
            tm = (t[1:] + t[:-1]) / 2
            speed = pixel
            pos = (center[1:] + center[:-1]) / 2
            arrows = np.diff(center, axis=0)
        unit = "km/h" if a.length else ("px/s" if a.verified_pts else "px/帧")
        label = "轴距或特征间距区间平均速度" if a.length else "特征中点像素速度"
        summary = f"车辆运动状态 · {a.target}\n{label} {min(speed):.2f}–{max(speed):.2f} {unit}，同位置匹配 {len(matches)} 处。"
        if not a.length:
            summary += " 像素速度受透视影响。"
        (out / "summary.txt").write_text(summary, encoding="utf8")
        fig, (top, ax) = plt.subplots(
            2,
            1,
            figsize=(12, 9),
            gridspec_kw={"height_ratios": [2, 1]},
            layout="constrained",
        )
        with Image.open(a.root / rows[0][F[13]]) as img:
            check(
                np.all(p >= 0) and np.all(p < np.array(img.size)), "坐标超出原始帧边界"
            )
            top.imshow(img)
        top.axis("off")
        top.set_title(f"{a.target} · {label}（{unit}）")
        draw(top, ids, center)
        top.plot(*center.T, color="#06E5DE", lw=2)
        for idx in np.unique(
            np.linspace(0, len(speed) - 1, min(6, len(speed)), dtype=int)
        ):
            z = np.array(pos[idx])
            vec = arrows[idx] / np.linalg.norm(arrows[idx])
            top.annotate(
                "",
                z + vec * img.width * 0.035,
                z,
                arrowprops={"arrowstyle": "->", "lw": 2, "color": "#FFD846"},
            )
            top.annotate(
                f"{speed[idx]:.1f}",
                z,
                xytext=(0, 14 if idx % 2 else -23),
                textcoords="offset points",
                ha="center",
                color="white",
                bbox={"boxstyle": "round", "fc": "#123649", "alpha": 0.88},
            )
        if a.event is not None and a.verified_pts and not a.length and details:
            tm = [float(r["mid"]) for r in details]
            speed = [1 / float(r["span"]) for r in details]
            unit = "同位置通过时间倒数（1/s）"
        ax.plot(tm, speed, ".-", color="#11667A")
        ax.grid(alpha=0.2)
        ax.set(
            xlabel="测量区间中点 PTS（s）" if a.verified_pts else "测量区间中点帧号",
            ylabel=unit,
        )
        ax.set_ylim(bottom=0)
        from .selection import mark

        mark(
            a,
            rows,
            out,
            ax,
            t,
            [(r["frame"], r["right"], 1 / float(r["span"])) for r in details],
            a.verified_pts,
        )
        fig.savefig(out / FIG["motion"], dpi=180)
        plt.close(fig)
