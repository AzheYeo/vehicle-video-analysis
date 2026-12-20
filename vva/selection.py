"""Full positions for manual frame selection."""

import numpy as np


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
