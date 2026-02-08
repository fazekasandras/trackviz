# gui\keyframe\hit_tester.py
# pixel → segment point index
from typing import Optional
from trackviz.core.keyframe.model import KeyframeSegment


class KeyframeHitTester:
    """
    Segédosztály: egérpozíció → keyframe pont index
    """

    def __init__(self, hit_radius_px: int = 8):
        self.hit_radius_px = hit_radius_px

    def hit_test(
        self,
        segment: KeyframeSegment,
        x_px: int,
        y_px: int,
        canvas_w: int,
        canvas_h: int
    ) -> Optional[int]:
        """
        Visszaadja az eltalált pont indexét vagy None-t
        """
        if not segment or not segment.points:
            return None

        for i, p in enumerate(segment.points):
            px = int(p.t * canvas_w)
            py = int((1.0 - p.value) * canvas_h)

            if abs(px - x_px) <= self.hit_radius_px and abs(py - y_px) <= self.hit_radius_px:
                return i

        return None
