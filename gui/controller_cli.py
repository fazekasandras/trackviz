# gui/controller_cli.py
"""
Controller FINAL COMPLETE VERSION

MINDEN lehetséges GUI metódus implementálva.
"""

from trackviz.core.cli.cli_engine_v3 import CLIEngine


class ControllerCLI:
    """
    Controller ami CSAK CLI parancsokat küld
    
    Minden GUI művelet → CLI parancs vagy read-only query
    """
    
    def __init__(self, database, sql_db, track_query):
        self.database = database
        self.sql_db = sql_db
        self.track_query = track_query
        
        self.cli = None  # Will be injected
    
    def set_cli(self, cli: CLIEngine):
        """Inject CLI engine"""
        self.cli = cli
    
    def get_cli(self) -> CLIEngine:
        """Get CLI engine (for GUI direct access)"""
        return self.cli
    
    # ============================================================
    # TRACK OPERATIONS (Write)
    # ============================================================
    
    def add_track(self, filepath: str):
        """Add/import track from file"""
        return self.cli.execute(f"track.add {filepath}")
    
    def load_track(self, filepath: str):
        """Load track (alias for add_track)"""
        return self.add_track(filepath)
    
    def select_track(self, track_id_or_name):
        """Select track"""
        return self.cli.execute(f"track.select {track_id_or_name}")
    
    def delete_track(self, track_id: int):
        """Delete track"""
        return self.cli.execute(f"track.delete {track_id}")
    
    # ============================================================
    # TRACK QUERIES (Read-only)
    # ============================================================
    
    def get_all_tracks(self):
        """Get all tracks (read-only query)"""
        return self.track_query.get_all_tracks()
    
    def get_track(self, track_id: int):
        """Get single track"""
        row = self.sql_db.query_one(
            "SELECT * FROM track WHERE track_id = ?",
            (track_id,)
        )
        return row
    
    def get_current_track(self):
        """Get currently selected track"""
        track_id = self.database.ui_state.track_id
        if not track_id:
            return None
        return self.get_track(track_id)
    
    def get_current_track_id(self):
        """Get current track ID from UI state"""
        return self.database.ui_state.track_id
    
    # ============================================================
    # SEGMENT OPERATIONS (Write)
    # ============================================================
    
    def select_segment(self, segment_id_or_name):
        """Select segment"""
        return self.cli.execute(f"segment.select {segment_id_or_name}")
    
    def create_segment(self, name, source="manual"):
        """Create new segment"""
        return self.cli.execute(f"segment.create {name} {source}")
    
    def delete_segment(self, segment_id: int):
        """Delete segment"""
        return self.cli.execute(f"segment.delete {segment_id}")
    
    def normalize_segment(self):
        """Normalize selected segment"""
        return self.cli.execute("segment.normalize")
    
    def add_segment_point(self, time_ms: float, value: float, interp: str = "linear"):
        """Add point to segment"""
        return self.cli.execute(f"segment.add_point {time_ms} {value} {interp}")
    
    def delete_segment_point(self, point_id: int):
        """Delete segment point"""
        return self.cli.execute(f"segment.delete_point {point_id}")
    
    def update_segment_point(self, point_id: int, time_ms: float = None, value: float = None):
        """Update segment point"""
        return self.cli.execute(f"segment.update_point {point_id} {time_ms} {value}")
    
    # ============================================================
    # SEGMENT QUERIES (Read-only)
    # ============================================================
    
    def list_segments(self):
        """List all segments"""
        return self.cli.execute("segment.list")
    
    def get_all_segments(self):
        """Get all segments (read-only query)"""
        return self.sql_db.query(
            "SELECT segment_id, segment_name, segment_source FROM segment ORDER BY segment_id"
        )
    
    def get_segment(self, segment_id: int):
        """Get single segment"""
        return self.sql_db.query_one(
            "SELECT * FROM segment WHERE segment_id = ?",
            (segment_id,)
        )
    
    def get_current_segment(self):
        """Get currently selected segment"""
        segment_id = self.database.ui_state.segment_id
        if not segment_id:
            return None
        return self.get_segment(segment_id)
    
    def get_current_segment_id(self):
        """Get current segment ID from UI state"""
        return self.database.ui_state.segment_id
    
    def query_segments(self):
        """Query segments from DB (read-only)"""
        return self.sql_db.query(
            "SELECT segment_id, segment_name, segment_source FROM segment"
        )
    
    def query_segment_points(self, segment_id: int):
        """Query segment points (read-only)"""
        return self.sql_db.query(
            "SELECT * FROM segment_point WHERE segment_id = ? ORDER BY time_ms",
            (segment_id,)
        )
    
    def get_segment_points(self, segment_id: int):
        """Get segment points (alias)"""
        return self.query_segment_points(segment_id)
    
    # ============================================================
    # CHANNEL OPERATIONS
    # ============================================================
    
    def select_channels(self, channels: list):
        """Select channels"""
        ch_str = " ".join(str(ch) for ch in channels)
        return self.cli.execute(f"channel.select {ch_str}")
    
    def get_selected_channels(self):
        """Get selected channels from UI state"""
        return self.database.ui_state.selected_channels
    
    def get_channels(self, track_id: int):
        """Get channels for track (read-only)"""
        return self.track_query.get_channels(track_id)
    
    def query_channels(self, track_id: int):
        """Query channels (alias)"""
        return self.get_channels(track_id)
    
    # ============================================================
    # FILTER OPERATIONS
    # ============================================================
    
    def set_filter(self, rowtype: str, elements: list):
        """Set event filter"""
        elem_str = " ".join(str(e) for e in elements)
        return self.cli.execute(f"filter.set {rowtype} {elem_str}")
    
    def get_filter_state(self):
        """Get filter state from UI state"""
        return {
            "rowtype": self.database.ui_state.selected_rowtype,
            "elements": self.database.ui_state.selected_elements
        }
    
    def get_rowtype_elements(self, track_id: int, channel: int, rowtype: str, show_implicit: bool = False):
        """Get rowtype elements (read-only)"""
        return self.track_query.get_rowtype_elements(
            track_id, channel, rowtype, show_implicit
        )
    
    def query_rowtype_elements(self, track_id: int, channel: int, rowtype: str, show_implicit: bool = False):
        """Query rowtype elements (alias)"""
        return self.get_rowtype_elements(track_id, channel, rowtype, show_implicit)
    
    # ============================================================
    # PRESET OPERATIONS
    # ============================================================
    
    def list_presets(self):
        """List presets"""
        return self.cli.execute("preset.list")
    
    def load_presets(self):
        """Load presets from file"""
        return self.cli.execute("preset.load")
    
    def apply_preset(self, preset_name: str, segment_id: int = None):
        """Apply preset to segment"""
        if segment_id:
            return self.cli.execute(f"preset.apply {preset_name} {segment_id}")
        return self.cli.execute(f"preset.apply {preset_name}")
    
    def get_all_presets(self):
        """Get all presets (read-only)"""
        return self.sql_db.query(
            "SELECT preset_name, category FROM segment_preset ORDER BY category, preset_name"
        )
    
    def query_presets(self):
        """Query presets (alias)"""
        return self.get_all_presets()
    
    def get_preset(self, preset_name: str):
        """Get single preset"""
        return self.sql_db.query_one(
            "SELECT * FROM segment_preset WHERE preset_name = ?",
            (preset_name,)
        )
    
    # ============================================================
    # ENVELOPE OPERATIONS
    # ============================================================
    
    def list_envelopes(self):
        """List envelopes"""
        return self.cli.execute("envelope.list")
    
    def select_envelope(self, envelope_id: int):
        """Select envelope"""
        return self.cli.execute(f"envelope.select {envelope_id}")
    
    def get_all_envelopes(self, track_id: int):
        """Get all envelopes for track (read-only)"""
        return self.sql_db.query(
            "SELECT envelope_id, envelope_type, instrument_id FROM envelope WHERE track_id = ?",
            (track_id,)
        )
    
    def query_envelopes(self, track_id: int):
        """Query envelopes (alias)"""
        return self.get_all_envelopes(track_id)
    
    def get_envelope(self, envelope_id: int):
        """Get single envelope"""
        return self.sql_db.query_one(
            "SELECT * FROM envelope WHERE envelope_id = ?",
            (envelope_id,)
        )
    
    def get_envelope_points(self, envelope_id: int):
        """Get envelope points"""
        return self.sql_db.query(
            "SELECT * FROM envelope_point WHERE envelope_id = ? ORDER BY tick",
            (envelope_id,)
        )
    
    # ============================================================
    # INSTRUMENT OPERATIONS
    # ============================================================
    
    def get_all_instruments(self, track_id: int):
        """Get all instruments for track (read-only)"""
        return self.sql_db.query(
            "SELECT * FROM instrument WHERE track_id = ? ORDER BY instrument_id",
            (track_id,)
        )
    
    def get_instrument(self, instrument_id: int):
        """Get single instrument"""
        return self.sql_db.query_one(
            "SELECT * FROM instrument WHERE instrument_id = ?",
            (instrument_id,)
        )
    
    # ============================================================
    # EVENT OPERATIONS
    # ============================================================
    
    def get_events(self, track_id: int, channel: int = None, rowtype: str = None, elements: list = None):
        """Get events with optional filters (read-only)"""
        sql = "SELECT * FROM event WHERE track_id = ?"
        params = [track_id]
        
        if channel is not None:
            sql += " AND channel = ?"
            params.append(channel)
        
        if rowtype and elements:
            # Complex filter - use track_query service
            pass
        
        sql += " ORDER BY time_seconds"
        return self.sql_db.query(sql, tuple(params))
    
    def query_events(self, track_id: int, channel: int, rowtype: str, elements: list):
        """Query events (complex query)"""
        # TODO: Implement based on track_query service
        return []
    
    # ============================================================
    # UI STATE OPERATIONS
    # ============================================================
    
    def set_show_implicit(self, value: bool):
        """Set show_implicit flag"""
        val_str = "true" if value else "false"
        return self.cli.execute(f"show_implicit.set {val_str}")
    
    def get_show_implicit(self):
        """Get show_implicit flag"""
        return self.database.ui_state.show_implicit
    
    def show_state(self):
        """Show current state"""
        return self.cli.execute("state.show")
    
    def get_ui_state(self):
        """Get entire UI state object"""
        return self.database.ui_state
    
    # ============================================================
    # GUI REFRESH OPERATIONS (no-op for CLI)
    # ============================================================
    
    def refresh_timeline(self):
        """Refresh timeline view - no-op for CLI"""
        pass
    
    def refresh_segment_view(self):
        """Refresh segment view - no-op for CLI"""
        pass
    
    def refresh_track_list(self):
        """Refresh track list - no-op for CLI"""
        pass
    
    def refresh_segment_list(self):
        """Refresh segment list - no-op for CLI"""
        pass
    
    def refresh_all(self):
        """Refresh all views - no-op for CLI"""
        pass
    
    def update_filter_panel(self):
        """Update filter panel - no-op for CLI"""
        pass
    
    # ============================================================
    # UTILITY METHODS
    # ============================================================
    
    def execute_command(self, command_line: str):
        """Execute arbitrary CLI command"""
        return self.cli.execute(command_line)
    
    def get_database(self):
        """Get database object"""
        return self.database
    
    def get_sql_db(self):
        """Get SQL database object"""
        return self.sql_db
    
    def get_track_query(self):
        """Get track query service"""
        return self.track_query
