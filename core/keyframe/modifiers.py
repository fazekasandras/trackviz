# core\keyframe\modifiers.py
# BPM snap, warp, quantize, future FX
from typing import Callable, List
from trackviz.core.keyframe.model import KeyframeSegment


SegmentModifier = Callable[[KeyframeSegment], None]


class SegmentModifierChain:
    """
    Modifier pipeline egy KeyframeSegmenthez
    """

    def __init__(self):
        self._modifiers: List[SegmentModifier] = []

    def add(self, modifier: SegmentModifier):
        self._modifiers.append(modifier)

    def clear(self):
        self._modifiers.clear()

    def apply(self, segment: KeyframeSegment):
        for mod in self._modifiers:
            mod(segment)


# ------------------------------------------------------------------
# BEÉPÍTETT MODIFIEREK
# ------------------------------------------------------------------

def bpm_snap_modifier(bpm: int):
    beat_ms = 60000 / bpm

    def _snap(segment: KeyframeSegment):
        for p in segment.points:
            p.t = round((p.t * segment.duration_ms) / beat_ms) * beat_ms / segment.duration_ms

    return _snap


def time_warp_modifier(power: float):
    def _warp(segment: KeyframeSegment):
        for p in segment.points:
            p.t = pow(p.t, power)

    return _warp


def quantize_value_modifier(steps: int):
    def _quant(segment: KeyframeSegment):
        for p in segment.points:
            p.value = round(p.value * steps) / steps

    return _quant
