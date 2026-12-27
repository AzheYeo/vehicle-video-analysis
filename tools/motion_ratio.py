"""局部运动倍率。传入同一段的六个 PTS 和五段沿主方向的有符号位移。"""
from math import isfinite
from statistics import median


def point_ratio(pts, displacement, *, min_expected):
    """返回中心段倍率。调用方按跟踪噪声设置最小可信预期位移。"""
    if len(pts) != 6 or len(displacement) != 5:
        raise ValueError("需要同一点的连续六帧")
    if not isfinite(min_expected) or min_expected < 0:
        raise ValueError("无效位移阈值")
    if any(x is None or not isfinite(x) for x in (*pts, *displacement)):
        return None
    dt = [b - a for a, b in zip(pts, pts[1:])]
    if min(dt) <= 0:
        return None
    mid = [(a + b) / 2 for a, b in zip(pts, pts[1:])]
    speed = [d / t for d, t in zip(displacement, dt)]
    if any(speed[i] <= 0 for i in (0, 1, 3, 4)):
        return None

    def interpolate(i, j):
        w = (mid[2] - mid[i]) / (mid[j] - mid[i])
        return (1 - w) * speed[i] + w * speed[j]

    expected = dt[2] * (0.7 * interpolate(1, 3) + 0.3 * interpolate(0, 4))
    return displacement[2] / expected if expected > min_expected else None


def aggregate(ratios, minimum=5):
    """每个目标、每个到达帧单独汇总，保留实际零位移。"""
    valid = [r for r in ratios if r is not None and isfinite(r)]
    if len(valid) < minimum:
        return len(valid), None, None
    center = median(valid)
    return len(valid), center, median(abs(x - center) for x in valid)
