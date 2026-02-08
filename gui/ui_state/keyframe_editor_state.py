# gui/ui_state/keyframe_editor_state.py

from trackviz.core.keyframe.state import ActiveKeyframeState

class KeyframeEditorUIState:
    def __init__(self):
        # -------- Active segment --------
        self.active_keyframe_state = ActiveKeyframeState()

        # -------- Graph interaction --------
        self.screen_points = []
        self.drag_mode = None        # "time" | "value" | None
        self.grid_snap_ms = 10

        # -------- Template --------
        self.template_points = []        # [{ms, value, interp}]
        self.generated_keyframes = {}    # time_sec -> list
        self.generated_times = []

        # -------- Presets --------
        self.keyframe_presets = {}       # name -> preset list
