# core/event/humanize.py
# RAW eseményt alakít át

from trackviz.core.event.raw_event import RawEvent
from trackviz.core.event.event import Event
from trackviz.core.event.selection_key import EventKey

NOTE_NAMES = ["C-", "C#", "D-", "D#", "E-", "F-", "F#", "G-", "G#", "A-", "A#", "B-"]


def humanize_note(note_value: int | None) -> str | None:
    if note_value is None:
        return None
    if 1 <= note_value <= 120:
        octave = (note_value - 1) // 12
        name = NOTE_NAMES[(note_value - 1) % 12]
        return f"{name}{octave}"
    return f"RAW_{note_value}"


def humanize_effect(effect: int | None, param: int | None) -> str | None:
    if effect is None:
        return None
    cmd = chr(ord("A") + effect) if effect < 26 else f"RAW_{effect}"
    if param is None:
        return cmd
    return f"{cmd}{param:02X}"


def humanize_event(raw: RawEvent) -> Event:
    return Event(
        key=EventKey(
            pattern=raw.pattern,
            row=raw.row,
            channel=raw.channel,
        ),
        note=humanize_note(raw.note_value),
        instrument=raw.instrument,
        volume=raw.volume,
        effect=humanize_effect(raw.effect, raw.param),
        time_seconds=raw.time_seconds,
    )
