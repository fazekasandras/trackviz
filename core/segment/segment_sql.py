# core/segment/segment.py

from trackviz.core.keyframe.model import KeyframeSegment, SegmentPoint, KeyframeSource


class SegmentSQLService:
    def __init__(self, sql_db):
        self.db = sql_db

    # -------------------------------------------------
    # CREATE
    # -------------------------------------------------

    def create_segment(
        self,
        *,
        track_id: int,
        name: str,
        source: str,
    ) -> int:
        """
        Létrehoz egy segment rekordot
        """
        segment_id = self.db.execute(
            """
            INSERT INTO segment (track_id, segment_source, segment_name)
            VALUES (?, ?, ?)
            """,
            (track_id, source, name),
        )
        return segment_id

    def insert_segment_points(
        self,
        *,
        segment_id: int,
        points: list[SegmentPoint],
    ):
        """
        Felülírja a segment_point táblát adott segment_id-re
        """
        self.db.execute(
            "DELETE FROM segment_point WHERE segment_id = ?",
            (segment_id,),
        )

        self.db.executemany(
            """
            INSERT INTO segment_point (segment_id, time_ms, value)
            VALUES (?, ?, ?)
            """,
            [
                (segment_id, p.t * p.duration_ms if hasattr(p, "duration_ms") else p.t, p.value)
                for p in points
            ],
        )

    # -------------------------------------------------
    # LOAD → KeyframeSegment
    # -------------------------------------------------

    def load_segment_as_keyframe(self, segment_id: int) -> KeyframeSegment | None:
        rows = self.db.query(
            """
            SELECT time_ms, value
            FROM segment_point
            WHERE segment_id = ?
            ORDER BY time_ms
            """,
            (segment_id,),
        )

        if not rows:
            return None

        times = [r["time_ms"] for r in rows]
        t0, t1 = min(times), max(times)
        duration = max(1.0, t1 - t0)

        points = [
            SegmentPoint(
                t=(r["time_ms"] - t0) / duration,
                value=r["value"],
            )
            for r in rows
        ]

        return KeyframeSegment(
            points=points,
            duration_ms=duration,
            source=KeyframeSource.DB,
            locked=False,
        )

    # -------------------------------------------------
    # METADATA
    # -------------------------------------------------

    def list_segments(self, track_id: int):
        return self.db.query(
            """
            SELECT segment_id, segment_name, segment_source
            FROM segment
            WHERE track_id = ?
            ORDER BY segment_id
            """,
            (track_id,),
        )
