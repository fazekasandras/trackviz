# gui/keyframe/editor_controller.py

from trackviz.gui.keyframe.hit_tester import KeyframeHitTester


class KeyframeEditorController:
    def __init__(self, gui, controller):
        self.gui = gui
        self.controller = controller

        self.drag_index = None

    # ---------------- events ----------------

    def on_mouse_down(self, event):
        segment = self.controller.get_active_segment()
        if not segment:
            return

        idx = self._hit_test(event.x, event.y, segment)
        self.drag_index = idx

    def on_mouse_drag(self, event):
        if self.drag_index is None:
            return

        self.controller.move_segment_point(
            index=self.drag_index,
            x=event.x,
            y=event.y,
            canvas=self.gui.kf_canvas
        )

        self.gui.refresh_keyframe_views()

    def on_mouse_up(self, event):
        self.drag_index = None

    def delete_selected(self):
        if self.drag_index is None:
            return
        self.controller.delete_segment_point(self.drag_index)
        self.drag_index = None
        self.gui.refresh_keyframe_views()

    # ---------------- helpers ----------------

    def _hit_test(self, x, y, segment, radius=6):
        canvas = self.gui.kf_canvas
        w = max(1, canvas.winfo_width())
        h = max(1, canvas.winfo_height())
        duration = segment.meta.get("duration_ms", 1)

        for i, p in enumerate(segment.segment_points):
            px = (p.time_ms / duration) * w
            py = h - (p.value * h)

            if abs(px - x) <= radius and abs(py - y) <= radius:
                return i

        return None
