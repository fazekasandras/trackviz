# core/automation/compiler.py
from trackviz.core.automation.curve import AutomationCurve
from trackviz.core.keyframe.model import Keyframe

class AutomationCurveCompiler:
    def compile(self, keyframes: list[Keyframe]) -> AutomationCurve:
        return AutomationCurve(sorted(keyframes, key=lambda k: k.time_ms))
