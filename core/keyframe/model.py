# core\keyframe\model.py
from dataclasses import dataclass, field
from enum import Enum

class KeyframeSource(Enum):
    ENVELOPE = "envelope"
    PRESET = "preset"
    MANUAL = "manual"

@dataclass(frozen=True)
class Keyframe:
    time_ms: int
    value: float
    source: KeyframeSource

@dataclass
class SegmentPoint:
    t: float          # 0.0 .. 1.0
    value: float

@dataclass
class KeyframeSegment:
    points: list[SegmentPoint]
    duration_ms: int
    source: KeyframeSource
    locked: bool = False
    
    def to_dict(self) -> dict:
        return {
            "duration_ms": self.duration_ms,
            "source": self.source.value,
            "points": [
                {"t": p.t, "value": p.value}
                for p in self.points
            ]
        }

    @staticmethod
    def from_dict(d: dict) -> "KeyframeSegment":
        return KeyframeSegment(
            duration_ms=d["duration_ms"],
            source=KeyframeSource(d["source"]),
            points=[
                SegmentPoint(p["t"], p["value"])
                for p in d["points"]
            ]
        )