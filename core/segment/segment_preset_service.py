# core/segment/segment_preset_service.py
import json
from pathlib import Path
from trackviz.database.database import SegmentPoint


class SegmentPresetService:
    def __init__(self, preset_path: str):
        self.preset_path = Path(preset_path)
        self._presets = None

    def load_presets(self) -> dict:
        if self._presets is None:
            with open(self.preset_path, "r", encoding="utf-8") as f:
                self._presets = json.load(f)
        return self._presets

    def create_points_from_preset(self, *, segment_id: int, preset_name: str):
        presets = self.load_presets()
        if preset_name not in presets:
            raise KeyError(f"Unknown preset: {preset_name}")

        points = []
        for p in presets[preset_name]:
            points.append(
                SegmentPoint(
                    point_id=None,
                    segment_id=segment_id,
                    time_ms=float(p["ms"]),
                    time_norm=0.0,  # BindService újraszámolja
                    value=float(p["value"]),
                    interpolation=p.get("interp", "linear")
                )
            )
        return points
