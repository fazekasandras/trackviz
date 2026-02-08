# core/event/instrument_memory.py
from typing import Iterable

def resolve_instrument_memory(
    events: Iterable[EventTable]
) -> Iterable[EventTable]:

    last_instr: dict[int, int] = {}

    for e in events:
        ch = e.channel

        if e.instrument is not None:
            last_instr[ch] = e.instrument
            e.instrument_resolved = e.instrument
            e.instrument_is_implicit = False
        else:
            if ch in last_instr:
                e.instrument_resolved = last_instr[ch]
                e.instrument_is_implicit = True
            else:
                e.instrument_resolved = None
                e.instrument_is_implicit = False

        yield e
