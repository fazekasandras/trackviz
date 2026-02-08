# core/event/raw_event.py
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class RawEvent:
    pattern: int | None
    row: int | None
    channel: int

    note_value: Optional[int]
    instrument: Optional[int]
    sample: Optional[int]

    volume: Optional[int]

    effect: Optional[int]
    param: Optional[int]

    time_seconds: float = 0.0
