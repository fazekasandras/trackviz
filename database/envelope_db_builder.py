# database/envelope_db_builder.py

from trackviz.database.database import EnvelopeTable, EnvelopePoint, SegmentPoint, SegmentTable
from typing import List


def build_envelope_db(track):
    track.envelopes.clear()

    envelope_id = 0
    envelope_point_id = 0

    for inst in track.instruments.values():

        for env_type in ("volume", "pan", "pitch"):
            enabled = inst.meta.get(f"envelope_{env_type}_enabled")
            points = inst.meta.get(f"envelope_{env_type}_points")

            if not enabled or not points:
                continue

            envelope_id += 1

            env = EnvelopeTable(
                envelope_id=envelope_id,
                instrument_id=inst.instrument_id,
                envelope_type=env_type,
                loop_start_tick=inst.meta.get("envelope_loop_start"),
                loop_end_tick=inst.meta.get("envelope_loop_end"),
                sustain_tick=inst.meta.get("envelope_sustain_point"),
                loop_start_seconds=None,
                loop_end_seconds=None,
                sustain_seconds=None,
            )

            track.envelopes[envelope_id] = {
                "table": env,
                "points": []
            }

            for p in points:
                envelope_point_id += 1

                # ⏱ tick → seconds (playback truth)
                time_sec = track.tick_time_map.get(p.tick)
                if time_sec is None:
                    continue

                ep = EnvelopePoint(
                    envelope_point_id=envelope_point_id,
                    envelope_id=envelope_id,
                    tick=p.tick,
                    time_seconds=time_sec,
                    value=p.value,
                    value_norm=_normalize_envelope_value(env_type, p.value),
                )

                track.envelopes[envelope_id]["points"].append(ep)

            # --- loop / sustain seconds ---
            _resolve_envelope_markers(track, env)

    return track.envelopes
    
# Normalizálás (GUI-hoz)
def _normalize_envelope_value(env_type, value):
    if env_type == "volume":
        return value / 64.0
    if env_type == "pan":
        return (value + 32) / 64.0
    if env_type == "pitch":
        return (value + 32) / 64.0
    return 0.0
    
# Loop / sustain seconds feloldása
def _resolve_envelope_markers(track, env: EnvelopeTable):
    if env.loop_start_tick is not None:
        env.loop_start_seconds = track.tick_time_map.get(
            env.loop_start_tick
        )

    if env.loop_end_tick is not None:
        env.loop_end_seconds = track.tick_time_map.get(
            env.loop_end_tick
        )

    if env.sustain_tick is not None:
        env.sustain_seconds = track.tick_time_map.get(
            env.sustain_tick
        )
				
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