"""Vertical line crossing in chronological order. Samples are (frame, PTS seconds, B x)."""
from math import isfinite


def crossing(x, start, samples, distance=None):
    """Return (first B frame, second B frame, fraction, time, dt, km/h) or None.

    Supply a single motion segment from the A frame, with None for missing B.
    """
    if not all(map(isfinite, (x, start))):
        return None
    if distance is not None and (not isfinite(distance) or distance <= 0):
        raise ValueError("参考点距离必须为正")
    hit = None
    for (j, t, a), (k, u, b) in zip(samples, samples[1:]):
        if k != j + 1 or not all(map(isfinite, (t, u))) or u <= t:
            return None
        if a is None or b is None:
            continue
        if not all(map(isfinite, (a, b))) or a == b == x:
            return None
        if not (a <= x < b or a >= x > b):
            continue
        p = (x - a) / (b - a)
        when = t if a == x else t + p * (u - t)
        dt = when - start
        if hit is not None or dt <= 0 or not 0 <= p < 1:
            return None
        hit = (j, k, p, when, dt, None if distance is None else 3.6 * distance / dt)
    return hit
