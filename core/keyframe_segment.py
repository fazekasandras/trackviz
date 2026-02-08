# core/keyframe_segment.py

class SegmentModifier:
    def apply(self, segment: KeyframeSegment) -> KeyframeSegment:
        raise NotImplementedError

