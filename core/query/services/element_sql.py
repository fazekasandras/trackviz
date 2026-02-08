# core/query/services/element_sql.py
from typing import Iterable, Dict, Any
from trackviz.app.persistence.sql_db import QueryContext


class ElementSQLService:
    def __init__(self, sql_db):
        self.db = sql_db
        self._last_elements = []

    def query_elements(
        self,
        ctx: QueryContext,
        channels: set[int],
        rowtype: str,
        show_implicit: bool = False,
        instrument_filter: int | None = None,
    ):
        """
        GUI számára groupolt logikai elemek.
        instrument_filter esetén csak az adott instrument eventjei.
        """
        if not ctx.track_id or not channels or not rowtype:
            return []

        sql, params = self._build_sql(ctx.track_id, channels)
        rows = self.db.query(sql, params)

        groups: dict[Any, dict] = {}

        for r in rows:
            inst = r["instrument_raw"] or r["imp_instrument_raw"]

            if not show_implicit and r["imp_instrument_raw"]:
                continue

            if instrument_filter is not None and inst != instrument_filter:
                continue

            key = self._group_key(r, rowtype)
            if key is None:
                continue

            if key not in groups:
                groups[key] = self._create_group_descriptor(r, rowtype)

            groups[key]["event_ids"].append(r["event_id"])
            groups[key]["count"] += 1

        self._last_elements = list(groups.values())
        return self._last_elements

    # ------------------------------------------------------------
    # SQL
    # ------------------------------------------------------------
    def _build_sql(self, track_id: int, channels: Iterable[int]):
        channel_q = ",".join("?" for _ in channels)
        sql = f"""
            SELECT *
            FROM event
            WHERE track_id = ?
              AND channel IN ({channel_q})
            ORDER BY event_id
        """
        return sql, [track_id, *channels]

    # ------------------------------------------------------------
    # GROUPING
    # ------------------------------------------------------------
    def _group_key(self, row, rowtype: str):
        if rowtype == "Instrument":
            return row["instrument_raw"] or row["imp_instrument_raw"]

        if rowtype == "Note":
            return row["note_human"] or row["note_raw"]

        if rowtype == "Volume":
            return row["volume_human"] or row["volume_raw"]

        if rowtype == "Effect":
            return (row["effect_raw"], row["effect_param_raw"])

        return None

    # ------------------------------------------------------------
    # DESCRIPTOR
    # ------------------------------------------------------------
    def _create_group_descriptor(self, row, rowtype: str) -> Dict[str, Any]:
        if rowtype == "Instrument":
            label = row["instrument_human"] or f"Instrument {row['instrument_raw']}"
            instrument_id = row["instrument_raw"] or row["imp_instrument_raw"]
        elif rowtype == "Note":
            label = row["note_human"] or f"Note {row['note_raw']}"
            instrument_id = None
        elif rowtype == "Volume":
            label = f"Volume {row['volume_human'] or row['volume_raw']}"
            instrument_id = None
        elif rowtype == "Effect":
            label = row["effect_human"] or f"Effect {row['effect_raw']}"
            instrument_id = None
        else:
            label = rowtype
            instrument_id = None

        return {
            "rowtype": rowtype,
            "instrument_id": instrument_id,
            "implicit": bool(row["imp_instrument_raw"]),
            "display_name": label,
            "event_ids": [],
            "count": 0,
        }

    # ------------------------------------------------------------
    # EVENT RESOLVE
    # ------------------------------------------------------------
    def query_events_by_ids(self, event_ids: list[int]):
        if not event_ids:
            return []

        placeholders = ",".join("?" for _ in event_ids)

        return self.db.query(f"""
            SELECT *
            FROM event
            WHERE event_id IN ({placeholders})
            ORDER BY time_seconds
        """, event_ids)
