# gui/segment_gui.py
from PyQt5.QtWidgets import QInputDialog, QMessageBox
from trackviz.app.services.bind_service import BindService

class SegmentGUI:
    def __init__(self, db, render_service):
        self.db = db
        self.render_service = render_service
        self.bind_service = BindService(db)

    # ----------------------
    # ADD POINT
    # ----------------------
    def on_add_point(self, segment_id):
        """
        GUI → Add new segment_point
        """
        time_ms, ok1 = QInputDialog.getDouble(None, "Add Point", "Time (ms):", min=0)
        value, ok2 = QInputDialog.getDouble(None, "Add Point", "Value:", min=-999999, max=999999)
        if not (ok1 and ok2):
            return

        # auto-calc time_norm
        time_norm = self._calc_time_norm(segment_id, time_ms)

        self.db.execute(
            """
            INSERT INTO segment_point(segment_id, time_ms, value, time_norm)
            VALUES (?, ?, ?, ?)
            """,
            (segment_id, time_ms, value, time_norm)
        )

        self._refresh_render(segment_id)

    # ----------------------
    # EDIT POINT
    # ----------------------
    def on_edit_point(self, point_id):
        point = self.db.query_one(
            "SELECT segment_id, time_ms, value FROM segment_point WHERE point_id = ?",
            (point_id,)
        )
        if not point:
            return

        time_ms, ok1 = QInputDialog.getDouble(None, "Edit Point", "Time (ms):", value=point["time_ms"], min=0)
        value, ok2 = QInputDialog.getDouble(None, "Edit Point", "Value:", value=point["value"], min=-999999, max=999999)
        if not (ok1 and ok2):
            return

        time_norm = self._calc_time_norm(point["segment_id"], time_ms)

        self.db.execute(
            """
            UPDATE segment_point
            SET time_ms = ?, value = ?, time_norm = ?
            WHERE point_id = ?
            """,
            (time_ms, value, time_norm, point_id)
        )

        self._refresh_render(point["segment_id"])

    # ----------------------
    # REMOVE POINT
    # ----------------------
    def on_remove_point(self, point_id):
        point = self.db.query_one(
            "SELECT segment_id FROM segment_point WHERE point_id = ?",
            (point_id,)
        )
        if not point:
            return

        ret = QMessageBox.question(None, "Remove Point", "Are you sure?", QMessageBox.Yes | QMessageBox.No)
        if ret != QMessageBox.Yes:
            return

        self.db.execute(
            "DELETE FROM segment_point WHERE point_id = ?",
            (point_id,)
        )

        self._refresh_render(point["segment_id"])

    # ----------------------
    # HELPERS
    # ----------------------
    def _calc_time_norm(self, segment_id, time_ms):
        rows = self.db.query(
            "SELECT time_ms FROM segment_point WHERE segment_id = ?",
            (segment_id,)
        )
        if not rows:
            return 0.0

        min_ms = min(r["time_ms"] for r in rows)
        max_ms = max(r["time_ms"] for r in rows)
        span = max(1, max_ms - min_ms)
        return (time_ms - min_ms) / span

    def _refresh_render(self, segment_id):
        """
        Frissíti az összes render_result értéket, ami ehhez a segmenthez kötődik
        """
        render_ids = self.db.query(
            "SELECT render_id FROM render WHERE segment_id = ?",
            (segment_id,)
        )
        for r in render_ids:
            self.bind_service.apply_to_render(r["render_id"], segment_id)
