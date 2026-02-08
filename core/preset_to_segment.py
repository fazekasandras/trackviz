# core\preset_to_segment.py
from trackviz.core.keyframe.model import KeyframeSegment, SegmentPoint, KeyframeSource

def preset_to_segment(preset_points):
    if not preset_points:
        return None

    times = [p["ms"] for p in preset_points]
    t0, t1 = min(times), max(times)
    duration = max(1, t1 - t0)

    points = [
        SegmentPoint(
            t=(p["ms"] - t0) / duration,
            value=p["value"]
        )
        for p in preset_points
    ]

    return KeyframeSegment(
        points=points,
        duration_ms=duration,
        source=KeyframeSource.PRESET,
        locked=False
    )
