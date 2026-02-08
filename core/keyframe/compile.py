# core\keyframe\compile.py
# Segment → KeyframeList (render)
from trackviz.core.keyframe.model import KeyframeSegment, Keyframe

def render_segment(segment: KeyframeSegment, start_ms: int) -> list[Keyframe]:
    return sorted(
        [
            Keyframe(
                time_ms=start_ms + int(p.t * segment.duration_ms),
                value=p.value,
                source=segment.source
            )
            for p in segment.points
        ],
        key=lambda k: k.time_ms
    )
