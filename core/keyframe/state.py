# core\keyframe\state.py

from dataclasses import dataclass, field
from trackviz.core.keyframe.model import KeyframeSegment, Keyframe
from trackviz.core.keyframe.compile import render_segment


@dataclass
class ActiveKeyframeState:
    segment: KeyframeSegment | None = None

    _rendered: list[Keyframe] = field(default_factory=list, init=False)
    _dirty: bool = True
    _last_start_ms: int | None = None

    def set_segment(self, segment: KeyframeSegment | None):
        self.segment = segment
        self._last_start_ms = None
        self._dirty = True