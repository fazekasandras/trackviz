# core/render/render_sql.py
from dataclasses import dataclass
from trackviz.app.services.bind_service import BindService


@dataclass
class RenderPoint:
    time_ms: float
    value: float


class RenderSQLService:
    def __init__(self, sql_db, segment_service):
        self.db = sql_db
        self.segments = segment_service

    # -------------------------------------------------
    def clear(self):
        self.db.execute("DELETE FROM render_result")
        self.db.execute("DELETE FROM render")

    # -------------------------------------------------
    def get_render_points(self) -> list[RenderPoint]:
        rows = self.db.query("""
            SELECT rr.time_ms, rr.value
            FROM render_result rr
            JOIN render r ON r.render_id = rr.render_id
            ORDER BY rr.time_ms
        """)

        return [
            RenderPoint(
                time_ms=row["time_ms"],
                value=row["value"]
            )
            for row in rows
        ]

    # -------------------------------------------------
    def build_from_events(self, events: list[dict], *, rowtype: str, segment_id: int):
        """
        Segment shape → per-event render points
        """

        segment_rows = self.segments.load_segment_points(segment_id)
        if not segment_rows:
            return

        bind_points = BindService.from_segment_rows(segment_rows)

        for ev in events:
            render_id = self.db.execute(
                """
                INSERT INTO render (event_id, rowtype, segment_id)
                VALUES (?, ?, ?)
                """,
                (ev["event_id"], rowtype, segment_id),
            )

            base_time_ms = ev["time_seconds"] * 1000.0

            rows = []
            for p in segment_rows:
                t_norm = p["time_norm"]
                val = BindService.sample(bind_points, t_norm)

                rows.append((
                    render_id,
                    base_time_ms + p["time_ms"],
                    val,
                ))

            self.db.executemany(
                """
                INSERT INTO render_result (render_id, time_ms, value)
                VALUES (?, ?, ?)
                """,
                rows,
            )
