# core/envelope_to_segment.py

from typing import List
from trackviz.database.database import EnvelopePoint, SegmentPoint, SegmentTable


def envelope_to_segment(
    *,
    segment_id: int,
    track_id: int,
    envelope_id: int,
    envelope_points: List[EnvelopePoint],
    lock_segment: bool = True,
) -> SegmentTable | None:
    """
    EnvelopePoint -> SegmentTable + SegmentPoint konverzió
    """

    if not envelope_points:
        return None

    # --- időtengely (ms) ---
    times_ms = [int(p.time_seconds * 1000) for p in envelope_points]

    t0 = min(times_ms)
    t1 = max(times_ms)
    duration_ms = max(1, t1 - t0)

    segment_points: List[SegmentPoint] = []

    for idx, (p, t_ms) in enumerate(zip(envelope_points, times_ms)):
        segment_points.append(
            SegmentPoint(
                s_point_id=idx,
                segment_id=segment_id,
                s_point_t=(t_ms - t0) / duration_ms,
                s_point_time_ms=t_ms - t0,
                s_point_value=p.value_norm,  # GUI / animáció-barát
            )
        )

    return SegmentTable(
        segment_id=segment_id,
        track_id=track_id,
        segment_points=segment_points,
        segment_source="envelope",
        segment_name=f"env-{envelope_id}",
        meta={
            "source_envelope_id": envelope_id,
            "locked": lock_segment,
            "duration_ms": duration_ms,
        },
    )
