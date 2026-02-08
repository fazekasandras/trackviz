# core/query/services/segment_sql.py
from typing import Optional
from trackviz.core.keyframe.model import KeyframeSegment
from trackviz.app.persistence.sql_db import QueryContext

class SegmentSQLService:
    def __init__(self, db):
        self.db = db

    # -------------------------------------------------
    # LOAD
    # -------------------------------------------------
    def load_segment_points(self, segment_id: int):
        return self.db.query(
            """
            SELECT point_id, time_ms, value, time_norm
            FROM segment_point
            WHERE segment_id = ?
            ORDER BY time_ms
            """,
            (segment_id,),
        )

    # -------------------------------------------------
    # CLEAR
    # -------------------------------------------------
    def clear_segment_points(self, segment_id: int):
        self.db.execute(
            "DELETE FROM segment_point WHERE segment_id = ?",
            (segment_id,),
        )

    # -------------------------------------------------
    # INSERT / UPDATE
    # -------------------------------------------------
    def insert_segment_point(
        self,
        *,
        segment_id: int,
        time_ms: float,
        value: float,
    ):
        self.db.execute(
            """
            INSERT INTO segment_point (segment_id, time_ms, value, time_norm)
            VALUES (?, ?, ?, 0.0)
            """,
            (segment_id, time_ms, value),
        )
        self.recalc_time_norm(segment_id)

    def update_segment_point(
        self,
        *,
        point_id: int,
        time_ms: float,
        value: float,
    ):
        self.db.execute(
            """
            UPDATE segment_point
            SET time_ms = ?, value = ?
            WHERE point_id = ?
            """,
            (time_ms, value, point_id),
        )

        row = self.db.query(
            "SELECT segment_id FROM segment_point WHERE point_id = ?",
            (point_id,),
        )
        if row:
            self.recalc_time_norm(row[0]["segment_id"])

    def delete_segment_point(self, point_id: int):
        row = self.db.query(
            "SELECT segment_id FROM segment_point WHERE point_id = ?",
            (point_id,),
        )
        self.db.execute(
            "DELETE FROM segment_point WHERE point_id = ?",
            (point_id,),
        )
        if row:
            self.recalc_time_norm(row[0]["segment_id"])

    # -------------------------------------------------
    # TIME NORMALIZATION
    # -------------------------------------------------
    def recalc_time_norm(self, segment_id: int):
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

        t0 = rows[0]["time_ms"]
        t1 = rows[-1]["time_ms"]
        duration = max(1e-9, t1 - t0)

        updates = []
        for r in rows:
            t_norm = (r["time_ms"] - t0) / duration
            updates.append((t_norm, r["point_id"]))

        self.db.executemany(
            """
            UPDATE segment_point
            SET time_norm = ?
            WHERE point_id = ?
            """,
            updates,
        )
