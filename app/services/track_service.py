# core/track_query_sql.py
class TrackQueryService:
    def __init__(self, db):
        self.db = db

    # -------------------- All Tracks --------------------
    def get_all_tracks(self) -> list[dict]:
        """Visszaadja az összes track_id-t és nevet a track táblából."""
        sql = """
            SELECT track_id, name
            FROM track
            ORDER BY track_id
        """
        rows = self.db.query(sql)
        return [{"track_id": r["track_id"], "name": r["name"]} for r in rows]

    # -------------------- Channels --------------------
    def get_channels(self, track_id: int) -> list[int]:
        rows = self.db.query("""
            SELECT DISTINCT channel
            FROM event
            WHERE track_id = ?
            ORDER BY channel
        """, (track_id,))
        return [row["channel"] for row in rows]

    # -------------------- Rowtype elements --------------------
    def get_rowtype_elements(
        self,
        track_id: int,
        channel: int,
        rowtype: str,
        show_implicit: bool = False
    ) -> list:

        if rowtype == "Instrument":
            if show_implicit:
                sql = """
                    SELECT DISTINCT COALESCE(instrument_raw, imp_instrument_raw) AS val
                    FROM event
                    WHERE track_id = ? AND channel = ?
                      AND (instrument_raw IS NOT NULL OR imp_instrument_raw IS NOT NULL)
                    ORDER BY val
                """
            else:
                sql = """
                    SELECT DISTINCT instrument_raw AS val
                    FROM event
                    WHERE track_id = ? AND channel = ?
                      AND instrument_raw IS NOT NULL
                    ORDER BY val
                """
            rows = self.db.query(sql, (track_id, channel))
            return [{"label": r["val"], "rowtype": "Instrument", "meta": {}} for r in rows]

        if rowtype == "Note":
            sql = """
                SELECT DISTINCT note_human AS val
                FROM event
                WHERE track_id = ? AND channel = ?
                  AND note_human IS NOT NULL
                ORDER BY val
            """
            rows = self.db.query(sql, (track_id, channel))
            return [{"label": r["val"], "rowtype": "Note", "meta": {}} for r in rows]

        if rowtype == "Volume":
            sql = """
                SELECT DISTINCT volume_human AS val
                FROM event
                WHERE track_id = ? AND channel = ?
                  AND volume_human IS NOT NULL
                ORDER BY val
            """
            rows = self.db.query(sql, (track_id, channel))
            return [{"label": r["val"], "rowtype": "Volume", "meta": {}} for r in rows]

        if rowtype == "Effect":
            sql = """
                SELECT DISTINCT effect_human AS val
                FROM event
                WHERE track_id = ? AND channel = ?
                  AND effect_human IS NOT NULL
                ORDER BY val
            """
            rows = self.db.query(sql, (track_id, channel))
            return [{"label": r["val"], "rowtype": "Effect", "meta": {}} for r in rows]

        return []
