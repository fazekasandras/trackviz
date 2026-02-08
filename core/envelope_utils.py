# core\envelope_utils.py
from trackviz.core.track_model import Envelope, EnvelopePoint

def eval_envelope(env: Envelope, tick: int):
    """
    Evaluate an IT-style envelope at a given tick.
    Linear interpolation between points.
    """

    if env is None or not env.enabled:
        return None

    pts = env.points
    if not pts:
        return None

    # before first point
    if tick <= pts[0].tick:
        return pts[0].value

    # between points
    for i in range(len(pts) - 1):
        a = pts[i]
        b = pts[i + 1]

        if a.tick <= tick <= b.tick:
            if b.tick == a.tick:
                return a.value

            t = (tick - a.tick) / (b.tick - a.tick)
            return a.value + t * (b.value - a.value)

    # after last point
    return pts[-1].value

