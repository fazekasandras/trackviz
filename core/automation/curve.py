# core/automation/curve.py
from dataclasses import dataclass
from typing import List
from trackviz.core.keyframe.model import Keyframe

@dataclass(frozen=True)
class AutomationCurve:
    keyframes: List[Keyframe]

    def value_at(self, time_ms: int) -> float:
        if not self.keyframes:
            return 0.0

        if time_ms <= self.keyframes[0].time_ms:
            return self.keyframes[0].value

        for k0, k1 in zip(self.keyframes, self.keyframes[1:]):
            if k0.time_ms <= time_ms <= k1.time_ms:
                t = (time_ms - k0.time_ms) / (k1.time_ms - k0.time_ms)
                return k0.value + t * (k1.value - k0.value)

        return self.keyframes[-1].value
