# core/segment/segment_edit_service.py
class SegmentEditService:
    def __init__(self, db, segment_sql, time_norm_service):
        self.db = db
        self.segment_sql = segment_sql
        self.time_norm = time_norm_service

    # ---------------- ADD ----------------
    def add_point(self, *, segment_id: int, time_ms: float, value: float):
        self.segment_sql.insert_segment_point(
            segment_id=segment_id,
            time_ms=time_ms,
            value=value,
        )
        self.time_norm.recalculate(segment_id)

    # ---------------- EDIT ----------------
    def edit_point(self, *, point_id: int, time_ms: float, value: float):
        self.db.execute("""
            UPDATE segment_point
            SET time_ms = ?, value = ?
            WHERE point_id = ?
        """, (time_ms, value, point_id))

        row = self.db.query_one("""
            SELECT segment_id FROM segment_point WHERE point_id = ?
        """, (point_id,))

        if row:
            self.time_norm.recalculate(row["segment_id"])

    # ---------------- REMOVE ----------------
    def remove_point(self, *, point_id: int):
        row = self.db.query_one("""
            SELECT segment_id FROM segment_point WHERE point_id = ?
        """, (point_id,))

        self.db.execute("""
            DELETE FROM segment_point WHERE point_id = ?
        """, (point_id,))

        if row:
            self.time_norm.recalculate(row["segment_id"])
