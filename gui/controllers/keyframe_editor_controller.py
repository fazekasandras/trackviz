# gui/controllers/keyframe_editor_controller.py

from trackviz.gui.keyframe.hit_tester import KeyframeHitTester


class KeyframeEditorController:
    def __init__(self, graph, controller, ui_state):
        self.graph = graph
        self.ctrl = controller
        self.ui = ui_state
        self.hit = KeyframeHitTester()

        self.drag_index: int | None = None
        self.selected_index: int | None = None

    # -------------------------------------------------

    def on_mouse_down(self, evt):
        seg = self.ctrl.state.segment
        if not seg:
            return

        w = self.graph.canvas.winfo_width()
        h = self.graph.canvas.winfo_height()

        idx = self.hit.hit_test(seg, evt.x, evt.y, w, h)

        # 🎯 SELECT / DRAG
        if idx is not None:
            self.selected_index = idx
            self.drag_index = idx
            return

        # ➕ INSERT
        if evt.state & 0x0001:  # SHIFT
            t = evt.x / max(1, w)
            v = self.graph.y_to_value(evt.y)
            self.ctrl.insert_point(t, v)
            self.ctrl.state.mark_dirty()
            return

        # ❌ click empty → deselect
        self.selected_index = None

    # -------------------------------------------------

    def on_mouse_drag(self, evt):
        if self.drag_index is None:
            return

        seg = self.ctrl.state.segment
        if not seg or seg.locked:
            return

        w = self.graph.canvas.winfo_width()

        # 🔁 SNAP
        snap = self.ui.grid_snap_ms
        duration = seg.duration_ms

        raw_t = evt.x / max(1, w)
        t_ms = raw_t * duration
        t_ms = round(t_ms / snap) * snap
        t = max(0.0, min(1.0, t_ms / duration))

        v = self.graph.y_to_value(evt.y)

        self.ctrl.move_point(self.drag_index, t, v)

    # -------------------------------------------------

    def on_mouse_up(self, evt):
        self.drag_index = None

    # -------------------------------------------------

    def delete_selected(self):
        if self.selected_index is None:
            return
        self.ctrl.delete_point(self.selected_index)
        self.selected_index = None

