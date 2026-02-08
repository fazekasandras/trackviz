# core/app.py
class TrackVizApp:
    def __init__(self, db):
        self.db = db
        self.sql = db.sql_db
        self.bind = BindService(self.sql)

    # ---- SCRIPT COMMAND ENTRY ----
    def exec(self, command: str) -> str:
        try:
            parts = command.strip().split()
            if not parts:
                return "empty command"

            cmd = parts[0]

            if cmd == "list_segments":
                return self._list_segments()

            if cmd == "add_point":
                return self._add_point(parts[1:])

            if cmd == "recalc":
                return self._recalc(parts[1:])

            return f"unknown command: {cmd}"

        except Exception as e:
            return f"ERROR: {e}"

    # ---- COMMAND IMPLEMENTATIONS ----

    def _list_segments(self):
        rows = self.sql.query(
            "SELECT segment_id, segment_name FROM segment"
        )
        return "\n".join(
            f"{r['segment_id']}: {r['segment_name']}"
            for r in rows
        )

    def _add_point(self, args):
        segment_id = int(args[0])
        time_ms = float(args[1])
        value = float(args[2])
        interp = args[3] if len(args) > 3 else "linear"

        self.sql.execute(
            """
            INSERT INTO segment_point
            (segment_id, time_ms, time_norm, value, interpolation)
            VALUES (?, ?, 0, ?, ?)
            """,
            (segment_id, time_ms, value, interp)
        )
        self.bind.recalc_segment(segment_id)
        return f"OK: point added to segment {segment_id}"

    def _recalc(self, args):
        segment_id = int(args[0])
        self.bind.recalc_segment(segment_id)
        return f"OK: segment {segment_id} recalculated"
