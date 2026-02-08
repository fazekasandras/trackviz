# core/segment/segment_point_service.py
from trackviz.core.segment.segment_time_norm_service import SegmentTimeNormService

class SegmentPointService:
    def __init__(self, db):
        self.db = db
        self.time_norm = SegmentTimeNormService(db)
            
    def add_point(self, segment_id: int, time_ms: float, value: float):
        self.db.execute(
            """
            INSERT INTO segment_point (segment_id, time_ms, value, time_norm)
            VALUES (?, ?, ?, 0)
            """,
            (segment_id, time_ms, value),
        )
        self.time_norm.recalc_time_norm(segment_id)
        
    def update_point(self, point_id: int, time_ms: float, value: float):
        seg = self.db.query(
            "SELECT segment_id FROM segment_point WHERE point_id = ?",
            (point_id,),
        )
        if not seg:
            return

        segment_id = seg[0]["segment_id"]

        self.db.execute(
            """
            UPDATE segment_point
            SET time_ms = ?, value = ?
            WHERE point_id = ?
            """,
            (time_ms, value, point_id),
        )

        self.time_norm.recalc_time_norm(segment_id)
        
    def delete_point(self, point_id: int):
        seg = self.db.query(
            "SELECT segment_id FROM segment_point WHERE point_id = ?",
            (point_id,),
        )
        if not seg:
            return

        segment_id = seg[0]["segment_id"]

        self.db.execute(
            "DELETE FROM segment_point WHERE point_id = ?",
            (point_id,),
        )

        self.time_norm.recalc_time_norm(segment_id)

