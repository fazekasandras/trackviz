# core/segment/segment_time_norm_service.py
class SegmentTimeNormService:
    def __init__(self, db):
        self.db = db

    def recalc_time_norm(self, segment_id: int):
        """
        Újraszámolja a segment_point.time_norm értékeket
        a segment összes pontjára.
        """

        rows = self.db.query(
            """
            SELECT point_id, time_ms
            FROM segment_point
            WHERE segment_id = ?
            ORDER BY time_ms
            """,
            (segment_id,),
        )

        if not rows:
            return

        times = [r["time_ms"] for r in rows]
        t0 = min(times)
        t1 = max(times)
        duration = max(1e-9, t1 - t0)

        updates = []
        for r in rows:
            time_norm = (r["time_ms"] - t0) / duration
            updates.append((time_norm, r["point_id"]))

        self.db.executemany(
            """
            UPDATE segment_point
            SET time_norm = ?
            WHERE point_id = ?
            """,
            updates,
        )
