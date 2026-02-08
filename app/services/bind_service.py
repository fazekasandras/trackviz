# core/bind/bind_service.py
from dataclasses import dataclass
from typing import List


@dataclass
class BindPoint:
    t: float       # 0..1
    value: float


class BindService:
    def __init__(self, db):
        self.db = db

    def recalc_segment(self, segment_id: int):
        rows = self.db.query(
            """
            SELECT point_id, time_ms
            FROM segment_point
            WHERE segment_id = ?
            ORDER BY time_ms
            """,
            (segment_id,)
        )

        if not rows:
            return

        t0 = rows[0]["time_ms"]
        t1 = rows[-1]["time_ms"]
        duration = max(1.0, t1 - t0)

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
            updates
        )

    # -------------------------------------------------
    # PUBLIC API
    # -------------------------------------------------
    @staticmethod
    def from_segment_rows(rows) -> List[BindPoint]:
        """
        SQL rows -> BindPoint list
        """
        return [
            BindPoint(
                t=float(r["time_norm"]),
                value=float(r["value"]),
            )
            for r in rows
        ]

    @staticmethod
    def sample(points: List[BindPoint], t: float) -> float:
        """
        Linear interpolation.
        points: sorted by t
        t: 0..1
        """

        if not points:
            return 0.0

        if t <= points[0].t:
            return points[0].value

        if t >= points[-1].t:
            return points[-1].value

        for i in range(len(points) - 1):
            a = points[i]
            b = points[i + 1]

            if a.t <= t <= b.t:
                if abs(b.t - a.t) < 1e-9:
                    return a.value

                alpha = (t - a.t) / (b.t - a.t)
                return a.value + alpha * (b.value - a.value)

        return points[-1].value
