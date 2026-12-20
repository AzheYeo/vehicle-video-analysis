"""Mobile camera observations and independently checked metric plane fits."""

import itertools
import json
import shutil

import numpy as np
from PIL import Image

from .common import FIELDS as F
from .common import FIG, check, coords, digest, fmt, plt, save, write


def project(H, x):
    y = np.c_[x, np.ones(len(x))] @ H.T
    check(np.all(abs(y[:, 2]) > 1e-10), "投影接近无穷远")
    return y[:, :2] / y[:, 2, None]


def normalize(x):
    mid = x.mean(axis=0)
    scale = np.sqrt(2) / np.linalg.norm(x - mid, axis=1).mean()
    check(np.isfinite(scale), "重复点")
    T = np.array([[scale, 0, -mid[0] * scale], [0, scale, -mid[1] * scale], [0, 0, 1]])
    return project(T, x), T


def homography(world, image):
    x, A = normalize(world)
    y, B = normalize(image)
    matrix = []
    for (u, v), (a, b) in zip(x, y):
        matrix.extend(
            [
                [u, v, 1, 0, 0, 0, -a * u, -a * v, -a],
                [0, 0, 0, u, v, 1, -b * u, -b * v, -b],
            ]
        )
    _, s, V = np.linalg.svd(matrix)
    check(s[7] > 1e-6 * s[0], "控制点退化")
    H = np.linalg.solve(B, V[-1].reshape(3, 3) @ A)
    if np.mean(world @ H[2, :2] + H[2, 2]) < 0:
        H = -H
    check(np.all(world @ H[2, :2] + H[2, 2] > 0), "控制点跨越地平线")
    return H


def pose(H, K, world):
    check(
        K.shape == (3, 3)
        and min(K[0, 0], K[1, 1]) > 0
        and np.allclose(K[2], [0, 0, 1]),
        "内参错误",
    )
    M = np.linalg.solve(K, H)
    M /= np.linalg.norm(M[:, :2], axis=0).mean()
    U, _, V = np.linalg.svd(M[:, :2], full_matrices=False)
    axes = U @ V
    R = np.column_stack((axes, np.cross(*axes.T)))
    t = M[:, 2]
    check(np.all(world @ R[2, :2] + t[2] > 0), "控制点不在相机前方")
    return K @ np.column_stack((axes, t)), R, t


def inside(p, points):
    # A point lies outside the hull if all vertex directions fit an open half-plane.
    delta = points - p
    angles = np.sort(np.arctan2(delta[:, 1], delta[:, 0]))
    return np.diff(np.r_[angles, angles[0] + 2 * np.pi]).max() <= np.pi + 1e-9


def solve(frame, case, limit, size):
    ids = frame["fit"]
    test = frame["check"]
    check(
        len(ids) >= 4 and len(test) >= 1 and not set(ids) & set(test),
        "至少四个控制点和一个独立检核点",
    )
    marks = {**ids, **test}
    w = np.array([case["world"][key] for key in marks], float)
    q = np.array(list(marks.values()), float)
    n = len(ids)
    check(
        w.shape == q.shape == (len(marks), 2)
        and np.isfinite(w).all()
        and np.all((q >= 0) & (q < size))
        and len(np.unique(w, axis=0)) == len(w),
        "点位无效或检核点重复",
    )
    H = homography(w[:n], q[:n])
    record = {}
    if case["mode"] == "camera":
        H, R, t = pose(H, np.array(case["K"], float), w)
        C = -R.T @ t
        check(C[2] > 0, "世界坐标需右手系且 Z 向上")
        record.update(R=R.tolist(), t=t.tolist(), center=C.tolist())
        point = C[:2]
    else:
        check(case["mode"] == "contact", "未知模式")
        uv = np.array(frame["contact"], float)
        check(
            uv.shape == (2,) and np.all((uv >= 0) & (uv < size)) and inside(uv, q[:n]),
            "接地点超出控制范围",
        )
        point = project(np.linalg.inv(H), uv[None])[0]
    residual = np.linalg.norm(project(H, w) - q, axis=1)
    error = np.linalg.norm(project(np.linalg.inv(H), q[n:]) - w[n:], axis=1)
    check(
        residual.max() <= limit and error.max() <= case["max_error_m"],
        "平面重投影或独立检核超限",
    )
    record.update(H=H.tolist(), residual_px=residual.tolist(), check_m=error.tolist())
    return point, record


def analyze(a, rows, out):
    check(a.length is None, "移动机位不可用固定机位轴距法")
    ids = np.array([int(r[F[0]]) for r in rows])
    check(len(ids) >= 2, "至少两帧")
    t = np.array([float(r[F[1]] or "nan") for r in rows]) if a.verified_pts else ids
    check(np.isfinite(t).all() and np.all(np.diff(t) > 0), "时间无效")
    for r in rows:
        for k in F[15:]:
            r[k] = ""
    if a.road:
        check(
            a.verified_pts and not a.points, "路面分析需要已核实时间及独立 --road 输入"
        )
        shutil.copyfile(a.road, out / "road.json")
        case = json.loads((out / "road.json").read_text(encoding="utf-8-sig"))
        check(
            case["manifest"] == digest(a.root / "sources/extraction/manifest.json"),
            "任务不匹配",
        )
        check(
            case["max_error_m"] > 0
            and np.isfinite(case["max_error_m"])
            and np.isfinite(a.limit)
            and a.limit > 0,
            "无效检核容差",
        )
        with Image.open(a.root / rows[0][F[13]]) as im:
            size = im.size
        samples = [solve(case["frames"][str(i)], case, a.limit, size) for i in ids]
        p = np.array([x for x, _ in samples])
        save(out / "fits.json", {str(i): r for i, (_, r) in zip(ids, samples)})
        unit = "km/h"
        label = "相机光心水平运动" if case["mode"] == "camera" else "目标接地点地面运动"
    else:
        check(a.points, "需要逐帧坐标")
        points = coords(a.points, out, rows)
        from .selection import trajectory

        trajectory(rows, points, out)
        return relative(a, rows, out, points, t, "移动或未知机位")
    return render(a, rows, out, p, t, label, unit)


def relative(a, rows, out, points, t, reason):
    p = points.mean(axis=1)
    label = "仅画面运动 · " + reason
    unit = "px/s" if a.verified_pts else "px/帧"
    return render(a, rows, out, p, t, label, unit)


def render(a, rows, out, p, t, label, unit):
    ids = np.array([int(r[F[0]]) for r in rows])
    speed = (
        np.linalg.norm(np.diff(p, axis=0), axis=1) / np.diff(t) * (3.6 if a.road else 1)
    )

    data = []
    for i, v in enumerate(speed, 1):
        if a.verified_pts:
            rows[i][F[17 if a.road else 15]] = fmt(v)
        data.append(
            {
                "frame": ids[i],
                "x0": fmt(p[i - 1, 0]),
                "y0": fmt(p[i - 1, 1]),
                "x1": fmt(p[i, 0]),
                "y1": fmt(p[i, 1]),
                "dt": fmt(t[i] - t[i - 1]),
                "speed": fmt(v),
                "unit": unit,
            }
        )
    write(out / "segments.csv", data)
    title = f"{a.target} · {label}"
    (out / "summary.txt").write_text(
        f"{title}\n相邻帧平均速率 {np.nanmin(speed):.2f}–{np.nanmax(speed):.2f} {unit}，有效 {np.isfinite(speed).sum()}/{len(speed)} 对。"
        if np.isfinite(speed).any()
        else title + " 无有效相邻对，仅展示点位。",
        encoding="utf8",
    )
    fig, (ax, bx) = plt.subplots(2, 1, figsize=(11, 7), layout="constrained")
    from .selection import draw

    draw(ax, ids, p)
    ax.plot(*p.T, ".-", color="#126b71")
    ax.set_aspect("equal", adjustable="datalim")
    if not a.road:
        ax.invert_yaxis()
    ax.set(
        title=title,
        xlabel="X (m)" if a.road else "X (px)",
        ylabel="Y (m)" if a.road else "Y (px)",
    )
    bx.plot((t[1:] + t[:-1]) / 2, speed, ".-", color="#155375")
    bx.set(
        xlabel="区间中点 PTS（s）" if a.verified_pts else "区间中点帧号",
        ylabel=unit,
        ylim=(0, None),
    )
    from .selection import mark

    mark(a, rows, out, bx, t, list(zip(ids[:-1], ids[1:], speed)), bool(a.road))
    fig.savefig(out / FIG["motion"], dpi=180)
    plt.close(fig)


def gates(a, rows, out):
    check(
        a.verified_pts and not a.road and not a.points and a.length is None,
        "区间法需独立数据和已核实时间",
    )
    shutil.copyfile(a.gates, out / "gates.json")
    check(a.event is None, "先分析运动状态选点，再独立核算区间速度")
    case = json.loads((out / "gates.json").read_text(encoding="utf-8-sig"))
    check(
        case["manifest"] == digest(a.root / "sources/extraction/manifest.json"),
        "任务不匹配",
    )
    check(
        case["reference"].strip() and case["distance_source"].strip(),
        "需说明通过判据与实测距离来源",
    )
    for r in rows:
        for k in F[15:]:
            r[k] = ""
    t = np.array([float(r[F[1]] or "nan") for r in rows])
    check(np.isfinite(t).all() and np.all(np.diff(t) > 0), "时间不连续")
    first = int(rows[0][F[0]])
    samples = []
    for mark in case["marks"]:
        i = mark["frame"] - first
        f = mark.get("fraction", 0)
        check(
            type(i) is int
            and 0 <= i < len(t)
            and 0 <= f < 1
            and (not f or (i + 1 < len(t) and mark.get("basis", "").strip())),
            "无效通过帧或插值依据缺失",
        )
        samples.append(
            (i, t[i] + (f * (t[i + 1] - t[i]) if f else 0), float(mark["metres"]))
        )
    check(len(samples) >= 2, "至少需要两个通过事件")
    data = []
    for (i, start, x), (j, end, y) in itertools.pairwise(samples):
        check(j > i and np.isfinite(y - x) and y > x, "通过帧和沿轨迹累计距离须递增")
        v = 3.6 * (y - x) / (end - start)
        rows[i][F[16]] = fmt(end - start)
        rows[i][F[17]] = fmt(v)
        data.append(
            {
                "start_frame": i + first,
                "end_frame": j + first,
                "start_s": start,
                "end_s": end,
                "distance_m": y - x,
                "kmh": v,
            }
        )
    write(out / "segments.csv", data)
    fig, ax = plt.subplots(figsize=(10, 4), layout="constrained")
    for r in data:
        ax.hlines(r["kmh"], r["start_s"], r["end_s"], color="#147574", lw=3)
        ax.annotate(
            f"{r['kmh']:.2f}",
            ((r["start_s"] + r["end_s"]) / 2, r["kmh"]),
            xytext=(0, 7),
            textcoords="offset points",
            ha="center",
        )
    ax.set(
        title=a.target + " · 实测路段平均速度",
        xlabel="PTS（s）",
        ylabel="km/h",
        ylim=(0, max(r["kmh"] for r in data) * 1.25),
    )
    fig.savefig(out / FIG["motion"], dpi=180)
    plt.close(fig)
    (out / "summary.txt").write_text(
        a.target
        + " · 实测路段平均速度（起始帧行）\n"
        + "\n".join(
            f"{r['start_frame']}–{r['end_frame']} 帧，{r['distance_m']:.3f} m，{r['end_s'] - r['start_s']:.6f} s，{r['kmh']:.2f} km/h"
            for r in data[:10]
        ),
        encoding="utf8",
    )
