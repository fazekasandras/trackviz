# core/keyframe/utils.py
def sample_segment(segment, t_norm: float) -> float:
    pts = segment.points
    if not pts:
        return 1.0

    if t_norm <= pts[0].t:
        return pts[0].value
    if t_norm >= pts[-1].t:
        return pts[-1].value

    for a, b in zip(pts, pts[1:]):
        if a.t <= t_norm <= b.t:
            k = (t_norm - a.t) / max(1e-6, b.t - a.t)
            return a.value * (1 - k) + b.value * k

    return 1.0
