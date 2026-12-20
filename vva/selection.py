"""Screen complete measurement windows before a sustained speed decline."""

import numpy as np

from .common import check, save


def select(samples, event, band, drop, n):
    check(n >= 3 and 0 < band < drop < 1, "须满足 0 < 稳定带 < 下降比例 < 1，至少三段")
    # start frame, final supporting frame, speed proxy. Do not include event frame.
    eligible = [
        (int(i), int(j), float(v))
        for i, j, v in samples
        if j < event and v > 0 and np.isfinite(v)
    ]
    if any(b[0] != a[0] + 1 for a, b in zip(eligible, eligible[1:])):
        return {"reason": "匹配窗口有缺口，请分段分析"}
    for k in range(n, len(eligible) - n + 1):
        prev = eligible[k - n : k]
        ref = float(np.median([v for _, _, v in prev]))
        stable = lambda r: abs(r[2] / ref - 1) <= band
        if not all(map(stable, prev)):
            continue
        j = k
        while (
            j < len(eligible)
            and eligible[j][2] < ref * (1 - band)
            and eligible[j][2] > ref * (1 - drop)
        ):
            j += 1
        follow = eligible[j : j + n]
        if len(follow) < n or not all(r[2] <= ref * (1 - drop) for r in follow):
            continue
        # Only use windows entirely before even the first possibly affected window.
        boundary = eligible[k][0]
        clean = []
        for r in reversed(eligible[:k]):
            if not stable(r):
                break
            if r[1] < boundary:
                clean.append(r)
        if len(clean) < n:
            return {"reason": "变化前完整稳定样本不足，请向前扩展取样"}
        return {
            "start": clean[-1][0],
            "end": clean[0][1],
            "transition": [boundary, follow[0][1]],
            "count": len(clean),
        }
    return {"reason": "未找到足够的稳定段及持续下降证据"}


def mark(a, rows, out, ax, t, samples, available=True):
    if a.event is None:
        return
    ids = [int(r["帧序号"]) for r in rows]
    check(ids[0] < a.event <= ids[-1] + 1, "事件帧须在区间内或紧接末帧")
    result = (
        select(samples, a.event, a.band, a.drop, a.support)
        if available
        else {"reason": "未核实时间或移动机位仅有相对像移"}
    )
    if "start" in result:
        low, high = result["transition"]
        start, end = result["start"], result["end"]
        if any(
            r["运动异常备注"]
            or r["相邻画面完全一致"] == "是"
            or "PTS 延长" in r["备注"]
            for r in rows
            if start < int(r["帧序号"]) <= high
        ):
            result = {"reason": "候选区间或变化段存在时序或像移异常，先核对连续性"}
        else:
            ax.axvspan(
                t[start - ids[0]],
                t[end - ids[0]],
                color="#0ba477",
                alpha=0.17,
                label="减速前候选",
            )
            ax.axvspan(
                t[low - ids[0]],
                t[high - ids[0]],
                color="#ef9224",
                alpha=0.2,
                label="变化待核",
            )
            ax.legend(loc="best", fontsize=9)
    note = (
        "不推荐选点。" + result["reason"]
        if "reason" in result
        else f"减速前候选第 {start}–{end} 帧，变化待核第 {low}–{high} 帧。排除跨界和后续测量。"
    )
    if a.event <= ids[-1]:
        ax.axvline(t[a.event - ids[0]], color="#b24236", ls=":")
    with (out / "summary.txt").open("a", encoding="utf8") as f:
        f.write(f"\n选点参考 · 事件帧 {a.event}。{note} 不推定驾驶人感知时刻。")
    save(
        out / "selection.json",
        {
            "event": a.event,
            "band": a.band,
            "drop": a.drop,
            "support": a.support,
            "result": result,
        },
    )


def trajectory(rows, p, out):
    from .common import fmt, write

    c = p.mean(axis=1)
    data = []
    for i, (r, points) in enumerate(zip(rows, p)):
        d = c[i] - c[i - 1] if i else np.full(2, np.nan)
        data.append(
            {
                "帧序号": r["帧序号"],
                "图片文件": r["图片文件"],
                "OSD时间": r["OSD时间"],
                "PTS时间_s": r["PTS时间_s"],
                **dict(
                    zip(
                        [
                            "前X",
                            "前Y",
                            "后X",
                            "后Y",
                            "中X",
                            "中Y",
                            "dx",
                            "dy",
                            "位移_px",
                        ],
                        map(fmt, [*points.ravel(), *c[i], *d, np.linalg.norm(d)]),
                        strict=True,
                    )
                ),
                "状态": "已定位" if np.isfinite(c[i]).all() else "点位缺失",
            }
        )
    write(out / "逐帧位置.csv", data)


def draw(ax, ids, c):
    ax.scatter(
        *c.T, c=ids, cmap="plasma", s=21, edgecolors="white", linewidths=0.4, zorder=4
    )
    valid = np.flatnonzero(np.isfinite(c).all(axis=1))
    for j, i in enumerate(valid[:: max(1, int(np.ceil(len(valid) / 7)))]):
        ax.annotate(
            f"F{ids[i]}",
            c[i],
            xytext=(0, 9 if j % 2 else -13),
            textcoords="offset points",
            fontsize=8,
            ha="center",
            zorder=5,
            color="white",
            bbox={"fc": "#142d47", "alpha": 0.8, "pad": 1},
        )
