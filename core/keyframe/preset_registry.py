# core\keyframe\preset_registry.py
# preset név → KeyframeSegment klón
import json
import copy
from pathlib import Path

from trackviz.core.keyframe.model import KeyframeSegment, SegmentPoint


class KeyframePresetRegistry:
    def __init__(self, preset_path: Path):
        self.preset_path = preset_path
        self._presets: dict[str, KeyframeSegment] = {}

    # -------------------------------------------------

    def load(self):
        if not self.preset_path.exists():
            self._presets = {}
            return

        with open(self.preset_path, "r", encoding="utf-8") as f:
            raw = json.load(f)

        self._presets = {
            name: KeyframeSegment.from_dict(data)
            for name, data in raw.items()
        }

    def save(self):
        data = {
            name: seg.to_dict()
            for name, seg in self._presets.items()
        }

        with open(self.preset_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    # -------------------------------------------------

    def list_names(self) -> list[str]:
        return sorted(self._presets.keys())

    def get_segment(self, name: str) -> KeyframeSegment:
        """
        ⚠️ Mindig CLONE-t ad vissza
        """
        return copy.deepcopy(self._presets[name])

    def save_segment(self, name: str, segment: KeyframeSegment):
        self._presets[name] = copy.deepcopy(segment)

    def delete(self, name: str):
        if name in self._presets:
            del self._presets[name]