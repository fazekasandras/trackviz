# analysis/event_to_keyframe_builders.py
"""
LEGACY / IMPORT HELPERS

Used only for building initial keyframe segments from events.
Not part of runtime automation.
"""

def volume_getter(ev):
    return ev.volume

def note_getter(ev):
    return ev.note / 120 if ev.note is not None else None

def effect_param_getter(effect_code):
    def _get(ev):
        if ev.effect == effect_code:
            return ev.param
        return None
    return _get
