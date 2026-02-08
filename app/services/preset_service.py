# database/segment_preset_loader.py
import json
from pathlib import Path


class SegmentPresetDBLoader:
    def __init__(self, db, preset_path: str):
        self.db = db
        self.preset_path = Path(preset_path)

    def load(self):
        if not self.preset_path.exists():
            return

        with open(self.preset_path, "r", encoding="utf-8") as f:
            presets = json.load(f)

        for name, points in presets.items():
            self._ensure_preset_segment(name, points)

    def _ensure_preset_segment(self, name: str, points: list[dict]):
        # már létezik?
        rows = self.db.query(
            """
            SELECT segment_id
            FROM segment
            WHERE segment_name = ?
              AND segment_source = 'preset'
            """,
            (name,)
        )

        if rows:
            return  # preset már bent van

        # --- segment ---
        segment_id = self.db.execute(
            """
            INSERT INTO segment (track_id, segment_name, segment_source)
            VALUES (?, ?, 'preset')
            """,
            (None, name)
        )

        # --- segment_point ---
        for p in points:
            self.db.execute(
                """
                INSERT INTO segment_point
                (segment_id, time_ms, time_norm, value, interpolation)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    segment_id,
                    float(p["ms"]),
                    0.0,  # később újraszámoljuk
                    float(p["value"]),
                    p.get("interp", "linear"),
                )
            )
