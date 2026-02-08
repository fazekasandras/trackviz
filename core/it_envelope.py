from dataclasses import dataclass
from typing import List, Tuple, Literal


EnvelopeType = Literal["volume", "pan", "pitch"]


@dataclass
class ITEnvelope:
    type: EnvelopeType

    enabled: bool
    loop: bool
    sustain: bool
    carry: bool

    loop_start: int | None = None
    loop_end: int | None = None
    sustain_point: int | None = None

    # list of (tick, value)
    points: List[Tuple[int, int]]
