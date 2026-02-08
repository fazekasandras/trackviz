# core/event/facets.py
from typing import Iterable, Set, Tuple
from trackviz.core.track_model import Event

def build_event_facets(
    events: Iterable[Event]
):
    notes: Set[str] = set()
    volumes: Set[int] = set()
    instruments: Set[int] = set()
    effects: Set[Tuple[int, int]] = set()

    for e in events:
        if e.instrument_resolved is not None:
            instruments.add(e.instrument_resolved)
        if e.note is not None:
            notes.add(e.note)
        if e.volume is not None:
            volumes.add(e.volume)
        if e.effect is not None and e.param is not None:
            effects.add((e.effect, e.param))

    return instruments, notes, volumes, effects
