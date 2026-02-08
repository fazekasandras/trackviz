from typing import Iterable
from trackviz.database.database_tables import EventTable


NOTE_TO_VALUE = {
    "C-": 0, "C#": 1, "D-": 2, "D#": 3,
    "E-": 4, "F-": 5, "F#": 6, "G-": 7,
    "G#": 8, "A-": 9, "A#": 10, "B-": 11,
}


def note_to_value(note: str | None) -> int | None:
    if not note or len(note) < 3:
        return None
    try:
        name = note[:2]
        octave = int(note[2:])
        return octave * 12 + NOTE_TO_VALUE.get(name, 0)
    except Exception:
        return None


class EventNormalizer:
    @staticmethod
    def normalize(events: Iterable[EventTable]) -> Iterable[EventTable]:
        """
        IN-PLACE normalizálás, nem hoz létre új Event-et
        """
        for e in events:

            # ---- NOTE VALUE ----
            if getattr(e, "note_value", None) is None and e.note:
                e.note_value = note_to_value(e.note)

            # ---- INSTRUMENT fallback ----
            if e.instrument is None:
                e.instrument = getattr(e, "sample", None)

            # ---- VOLUME clamp ----
            if e.volume is not None:
                e.volume = max(0, min(127, int(e.volume)))

            yield e
