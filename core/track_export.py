# core/track_export.py
"""
Export JSON
 └─ track_state.get_current_track()
     └─ export_track_to_json(track)
"""
import json
from pathlib import Path

def export_track_to_json(track, path):
    data = {
        "name": track.name,
        "source_path": getattr(track, "source_path", None),
        "format": track.format,
        "duration": track.duration_estimate_s,

        "channels": track.channel_count,
        "instruments": track.instruments_meta,
        "envelopes": track.envelopes or [],

        "events": []
    }

    for ev in track.events:
        data["events"].append({
            "time": ev.time_seconds,
            "pattern": ev.pattern_order,
            "row": ev.row,
            "channel": ev.channel,
            "note": ev.note,
            "instrument": ev.instrument,
            "volume": ev.volume,
            "effect": ev.effect,
            "param": ev.param
        })

    Path(path).write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf8"
    )
