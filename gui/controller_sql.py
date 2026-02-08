from __future__ import annotations
from trackviz.app.services.track_service import TrackQueryService
# gui/controller_sql.py
import json
#from trackviz.app.persistence.sql_db import QueryContext
#from trackviz.core.track_query_sql import TrackQueryService
from trackviz.database.track_builder_sql import TrackBuilderSQL
from trackviz.core.time_engine_sql import apply_time_engine_sql
from trackviz.core.query.services.element_sql import ElementSQLService
from trackviz.core.query.services.segment_sql import SegmentSQLService
from trackviz.core.render.render_sql import RenderSQLService
from trackviz.core.segment.segment_point_service import SegmentPointService
from trackviz.core.segment.segment_time_norm_service import SegmentTimeNormService
from trackviz.core.segment.segment_edit_service import SegmentEditService

class Controller:
    def __init__(self, database, sql_db, track_query: TrackQueryService = None, gui=None):
        self.db = database
        self.sql_db = sql_db
        self.track_query = track_query
        self.gui = gui
        self.segment_points = SegmentPointService(self.sql_db)
        self.cli = None

        # TrackQueryService kompatibilitás miatt
        self.track_query = track_query

        # Builder közvetlenül az SQL DB-re dolgozik
        self.builder = TrackBuilderSQL(sql_db)

        # Aktuális QueryContext inicializálása
        self._update_ctx()

        # Query szolgáltatások (ElementSQLService példány)
        self.queries = type("Queries", (), {})()
        self.queries.elements = ElementSQLService(self.sql_db)
        
        # QUERY SERVICES
        self.segment_service = SegmentSQLService(self.sql_db)

        # RENDER SERVICE
        self.render = RenderSQLService(
            self.sql_db,
            self.segment_service
        )
        self.segment_time_norm = SegmentTimeNormService(self.sql_db)
        self.segment_edit = SegmentEditService(
            self.sql_db,
            self.segment_service,
            self.segment_time_norm,
        )
    # -------------------------
    # CLI INTEGRÁCIÓ (CLIEngine)
    # -------------------------

    def set_cli(self, cli):
        self.cli = cli
        print("CLI engine bekötve a Controllerhez:", cli)

    # ---------------- SCRIPT ----------------
    def run_script(self, script_text: str) -> list[str]:
        if not self.cli:
            return ["[ERROR] CLI not initialized"]

        return self.cli.run_batch(script_text)
        
    # ---------------- CLI ----------------
    def get_cli(self):
        return self.cli

    # ----------------- CONTEXT / UISTATE ----------------
    def _build_ctx(self) -> QueryContext:
        ui = self.db.ui_state

        try:
            selected_channels = set(json.loads(getattr(ui, "selected_channels", "[]")))
        except Exception:
            selected_channels = set()

        try:
            selected_elements = set(json.loads(getattr(ui, "selected_elements", "[]")))
        except Exception:
            selected_elements = set()

        return QueryContext(
            track_id=getattr(ui, "active_track_id", None),
            active_envelope_id=getattr(ui, "active_envelope_id", None),
            active_instrument_id=getattr(ui, "active_instrument_id", None),
            active_segment_id=getattr(ui, "active_segment_id", None),
            selected_channels=selected_channels,
            selected_rowtype=getattr(ui, "selected_rowtype", None),
            show_implicit=getattr(ui, "show_implicit", False),
            selected_elements=selected_elements
        )

    def _update_ctx(self):
        self._ctx = self._build_ctx()

    def _refresh_gui(self):
        if self.gui:
            self.gui.refresh_all()

    # ----------------- UI STATE SET ----------------
    def _set(self, attr_name: str, value):
        if attr_name in ("selected_channels", "selected_elements"):
            json_value = json.dumps(list(value))
        elif attr_name == "show_implicit":
            json_value = int(value)
        else:
            json_value = value

        setattr(self.db.ui_state, attr_name, json_value if attr_name in ("selected_channels", "selected_elements") else value)

        self.sql_db.execute(f"""
            INSERT INTO ui_state (state_id, {attr_name})
            VALUES (1, ?)
            ON CONFLICT(state_id) DO UPDATE SET {attr_name}=excluded.{attr_name}
        """, (json_value,))

        self._update_ctx()
        self._refresh_gui()
        
    def set_active_instrument(self, instrument_id: int):
        self._set("active_instrument_id", instrument_id)
    # ----------------- TRACK -----------------
    def get_all_tracks(self):
        return self.sql_db.query("""
            SELECT track_id, name, source_path, duration_estimate_s
            FROM track
            ORDER BY track_id
        """)

    def add_track(self, path: str):
        print(f"[Controller] Importing track: {path}")
        track_id = self.builder.import_track(path)
        apply_time_engine_sql(self.sql_db, track_id)
        self.select_track(track_id)

    def select_track(self, track_id: int):
        self._set("active_track_id", track_id)

    # ----------------- CHANNELS / ROWTYPE -----------------
    def select_channels(self, channels: set[int]):
        self._set("selected_channels", channels)

    def select_rowtype(self, rowtype: str):
        self._set("selected_rowtype", rowtype)

    # ----------------- ELEMENTS -----------------
    def get_visible_elements(self):
        """
        Lekérdezi a jelenleg kiválasztott track, csatornák és rowtype elemeit.
        """
        ctx = self._ctx
        if not ctx.track_id or not ctx.selected_rowtype:
            return []

        channels = ctx.selected_channels or {0}

        # Elemlekérdezés a SQL szolgáltatással
        elements = self.queries.elements.query_elements(ctx, channels, ctx.selected_rowtype, ctx.show_implicit)

        # cache a GUI-hoz
        self.queries.elements._last_elements = elements

        return elements

    def select_elements(self, elements: set):
        self._set("selected_elements", elements)

    def get_selected_events(self):
        return getattr(self, "_selected_events", [])
        
    def get_instrument_notes(self):
        ctx = self._ctx
        if not ctx.active_instrument_id:
            return []

        return self.queries.elements.query_elements(
            ctx=ctx,
            channels=ctx.selected_channels or {0},
            rowtype="Note",
            show_implicit=ctx.show_implicit,
            instrument_filter=ctx.active_instrument_id,
        )
    def get_instrument_volumes(self):
        ctx = self._ctx
        if not ctx.active_instrument_id:
            return []

        return self.queries.elements.query_elements(
            ctx=ctx,
            channels=ctx.selected_channels or {0},
            rowtype="Volume",
            show_implicit=ctx.show_implicit,
            instrument_filter=ctx.active_instrument_id,
        )

    # ----------------- ENVELOPES -----------------
    def list_envelopes(self):
        track_id = self._ctx.track_id
        if not track_id:
            return []

        rows = self.sql_db.query("""
            SELECT e.envelope_id,
                   e.envelope_type,
                   i.instrument_id
            FROM envelope e
            JOIN instrument i ON i.instrument_id = e.instrument_id
            WHERE i.track_id = ?
            ORDER BY e.envelope_id
        """, (track_id,))

        return [
            (r["envelope_id"], f"{r['envelope_type']} – Instrument {r['instrument_id']}")
            for r in rows
        ]

    def select_envelope(self, envelope_id: int | None):
        self._set("active_envelope_id", envelope_id)

    def get_active_envelope(self):
        env_id = self._ctx.active_envelope_id
        if not env_id:
            return None

        rows = self.sql_db.query("""
            SELECT time_seconds, value_norm
            FROM envelope_point
            WHERE envelope_id = ?
            ORDER BY time_seconds
        """, (env_id,))

        points = [{"time": r["time_seconds"], "value": r["value_norm"]} for r in rows]

        return {
            "envelope_id": env_id,
            "points": points,
            "meta": self._get_envelope_meta(env_id),
        }

    def _get_envelope_meta(self, envelope_id: int) -> dict:
        rows = self.sql_db.query("""
            SELECT e.envelope_type,
                   e.loop_start_seconds,
                   e.loop_end_seconds,
                   e.sustain_seconds,
                   i.instrument_id
            FROM envelope e
            JOIN instrument i ON i.instrument_id = e.instrument_id
            WHERE e.envelope_id = ?
        """, (envelope_id,))

        if not rows:
            return {}

        r = rows[0]
        return {
            "type": r["envelope_type"],
            "instrument_id": r["instrument_id"],
            "loop_start": r["loop_start_seconds"],
            "loop_end": r["loop_end_seconds"],
            "sustain": r["sustain_seconds"],
            "source": "envelope",
        }
    # ----------------- SEGMENT -----------------
    def set_active_segment(self, segment_id: int | None):
        self._set("active_segment_id", segment_id)
        
    def list_segment_points(self, segment_id: int):
        return self.segment_points.list_points(segment_id)

    def apply_segment_preset(self, preset_name: str):
        ctx = self.ctx
        if not ctx.active_segment_id:
            return

        svc = SegmentPresetService("gui/segment_presets.json")
        points = svc.create_points_from_preset(
            segment_id=ctx.active_segment_id,
            preset_name=preset_name
        )

        self.sql_db.delete(
            "DELETE FROM segment_point WHERE segment_id = ?",
            (ctx.active_segment_id,)
        )

        for p in points:
            self.sql_db.execute(
                """
                INSERT INTO segment_point
                (segment_id, time_ms, time_norm, value, interpolation)
                VALUES (?, ?, ?, ?, ?)
                """,
                (p.segment_id, p.time_ms, 0.0, p.value, p.interpolation)
            )

        # time_norm újraszámítás
        self.bind_service.recalc_segment(ctx.active_segment_id)

        self.refresh()
    # -------------------------
    # SEGMENT POINT HANDLERS
    # -------------------------

    def add_segment_point(self, segment_id: int, time_ms: float, value: float):
        """
        Adds a point and refreshes.
        """
        self.segment_service.insert_segment_point(
            segment_id=segment_id,
            time_ms=time_ms,
            value=value,
        )

    def edit_segment_point(self, point_id: int, time_ms: float, value: float):
        """
        Edits an existing point and refreshes.
        """
        self.segment_service.update_segment_point(
            point_id=point_id,
            time_ms=time_ms,
            value=value,
        )

    def remove_segment_point(self, point_id: int):
        """
        Removes a point.
        """
        self.segment_service.delete_segment_point(point_id)

    
    # ----------------- SEGMENT STUBS -----------------
    def segment_invert_value(self):
        print("[Controller] segment_invert_value()")

    def segment_normalize(self):
        print("[Controller] segment_normalize()")

    def segment_clamp_value(self, min_value: float, max_value: float):
        print(f"[Controller] segment_clamp_value({min_value}, {max_value})")

    def segment_mirror_time(self):
        print("[Controller] segment_mirror_time()")

    def segment_time_warp(self, factor: float):
        print(f"[Controller] segment_time_warp(factor={factor})")

    # ----------------- UI FLAGS -----------------
    def set_show_implicit(self, value: bool):
        self.db.ui_state.show_implicit = value
        self._update_ctx()
        if self.gui:
            self.gui.refresh_element_list()
            if self._ctx.selected_rowtype == "Instrument":
                self.gui.refresh_instrument_sub_lists()
    # ----------------- RENDER -----------------
    def build_render_from_event_ids(self, event_ids: set[int], rowtype: str):
        if not event_ids:
            return

        ctx = self._ctx
        if not ctx or not getattr(ctx, "active_segment_id", None):
            print("[WARN] No active segment selected")
            return

        events = self.queries.elements.query_events_by_ids(list(event_ids))

        self.render.clear()
        self.render.build_from_events(
            events,
            rowtype=rowtype,
            segment_id=ctx.active_segment_id
        )

        if self.gui:
            self.gui.draw_preview()

    def get_preview_points(self):
        return self.render.get_render_points()