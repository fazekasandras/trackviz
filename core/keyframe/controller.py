# core/keyframe/controller.py
"""
PUBLIC CONTROLLER API (GUI contract)

Track:
- add_track(path)
- select_track(track_id)
- get_current_track()

Selection:
- select_channels(channels)
- select_rowtype(rowtype)
- select_elements(elements)
- select_envelope(envelope_id)

Segment ops:
- segment_invert_value()
- segment_normalize()
- segment_clamp(min, max)
- segment_mirror_time()
- segment_time_warp(factor)

Keyframe edit:
- move_segment_point(index, x, y, canvas)
"""

from trackviz.core.keyframe.model import (
    KeyframeSegment,
    SegmentPoint,
    KeyframeSource,
)
from trackviz.core.keyframe.modifiers import SegmentModifierChain
from trackviz.core.keyframe.state import ActiveKeyframeState
from trackviz.core.keyframe.preset_registry import KeyframePresetRegistry


class KeyframeController:
    """
    Core keyframe editor logika.
    UI-agnosztikus.
    """

    def __init__(
        self,
        state: ActiveKeyframeState,
        presets: KeyframePresetRegistry,
    ):
        self.state = state
        self.presets = presets
        self.modifiers = SegmentModifierChain()
        
    def _require_ctx(self) -> QueryContext:
        ui = self.db.ui_state

        if ui.active_track_id is None:
            raise RuntimeError("No active_track_id in UIState")

        return QueryContext(
            track_id=ui.active_track_id,
            ui=ui
        )
    # -------------------------------------------------
    # SEGMENT CONTROL
    # -------------------------------------------------

    def set_segment(self, segment: KeyframeSegment | None):
        self.state.set_segment(segment)

    def clear_segment(self):
        self.state.set_segment(None)
        
    def save_current_segment(self):
        """
        Aktív KeyframeSegment mentése DB-be
        """
        seg = self.state.segment
        if not seg:
            return

        ctx = self._require_ctx()
        track_id = ctx.track_id

        # --- új segment ---
        segment_id = self.db.segments.create_segment(
            track_id=track_id,
            name=seg.name or "segment",
            source=seg.source.value if hasattr(seg.source, "value") else str(seg.source),
        )

        # --- pontok ---
        for p in seg.points:
            time_ms = p.t * seg.duration_ms
            self.db.segments.insert_segment_point(
                segment_id=segment_id,
                time_ms=time_ms,
                value=p.value,
            )

        # --- UI state frissítés ---
        self.db.ui_state.set_active_segment(segment_id)

    # -------------------------------------------------
    # POINT OPERATIONS
    # -------------------------------------------------

    def insert_point(self, t: float, value: float):
        seg = self.state.segment
        if not seg or seg.locked:
            return

        seg.points.append(SegmentPoint(t, value))
        seg.points.sort(key=lambda p: p.t)
        self.state.mark_dirty()

    def move_point(self, index: int, t: float, value: float):
        seg = self.state.segment
        if not seg or seg.locked:
            return

        if not (0 <= index < len(seg.points)):
            return

        p = seg.points[index]
        p.t = max(0.0, min(1.0, t))
        p.value = max(0.0, min(1.0, value))
        self.state.mark_dirty()

    def delete_point(self, index: int):
        seg = self.state.segment
        if not seg or seg.locked:
            return

        if 0 <= index < len(seg.points):
            del seg.points[index]
            self.state.mark_dirty()

    # -------------------------------------------------
    # PRESETS
    # -------------------------------------------------

    def load_preset(self, name: str):
        seg = self.presets.get_segment(name)
        seg.source = KeyframeSource.PRESET
        self.set_segment(seg)

    def save_preset(self, name: str):
        seg = self.state.segment
        if not seg:
            return
        self.presets.save_segment(name, seg)

    # -------------------------------------------------
    # MODIFIERS
    # -------------------------------------------------

    def clear_modifiers(self):
        self.modifiers.clear()

    def add_modifier(self, modifier):
        self.modifiers.add(modifier)

    def apply_modifiers(self):
        seg = self.state.segment
        if not seg or seg.locked:
            return

        self.modifiers.apply(seg)
        self.state.mark_dirty()
