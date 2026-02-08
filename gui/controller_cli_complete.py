# gui/controller_cli.py
"""
Controller v3 - Complete Pure CLI Proxy

MINDEN GUI művelet → CLI parancs
SEMMI üzleti logika
"""

from trackviz.core.cli.cli_engine_v3 import CLIEngine


class ControllerCLI:
    """
    Controller ami CSAK CLI parancsokat küld
    
    Nincs benne üzleti logika.
    Minden metódus → CLI parancs.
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
    # TRACK OPERATIONS
    # ============================================================
    
    def add_track(self, filepath: str):
        """Add/import track from file"""
        return self.cli.execute(f"track.add {filepath}")
    
    def load_track(self, filepath: str):
				result = self.cli.execute(f"track.load {filepath}")
		    # Frissítések GUI-ban
		    self.gui.update_track_info()
		    self.gui.refresh_timeline()
				return result.success
    
    def list_tracks(self):
        """List all tracks"""
        return self.cli.execute("track.list")
    
    def select_track(self, track_id_or_name):
        """Select track"""
        return self.cli.execute(f"track.select {track_id_or_name}")
    
    # ============================================================
    # SEGMENT OPERATIONS
    # ============================================================
    
    def list_segments(self):
        """List all segments"""
        return self.cli.execute("segment.list")
    
    def select_segment(self, segment_id_or_name):
        """Select segment"""
        return self.cli.execute(f"segment.select {segment_id_or_name}")
    
    def create_segment(self, name, source="manual"):
        """Create new segment"""
        return self.cli.execute(f"segment.create {name} {source}")
    
    def normalize_segment(self):
        """Normalize selected segment"""
        return self.cli.execute("segment.normalize")
    
    def add_segment_point(self, time_ms: float, value: float, interp: str = "linear"):
        """Add point to segment"""
        return self.cli.execute(f"segment.add_point {time_ms} {value} {interp}")
    
    def delete_segment_point(self, point_id: int):
        """Delete segment point"""
        return self.cli.execute(f"segment.delete_point {point_id}")
    
    # ============================================================
    # CHANNEL & FILTER OPERATIONS
    # ============================================================
    
    def select_channels(self, channels: list):
        """Select channels"""
        ch_str = " ".join(str(ch) for ch in channels)
        return self.cli.execute(f"channel.select {ch_str}")
    
    def set_filter(self, rowtype: str, elements: list):
        """Set event filter"""
        elem_str = " ".join(str(e) for e in elements)
        return self.cli.execute(f"filter.set {rowtype} {elem_str}")
    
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
    
    # ============================================================
    # ENVELOPE OPERATIONS
    # ============================================================
    
    def list_envelopes(self):
        """List envelopes"""
        return self.cli.execute("envelope.list")
    
    def select_envelope(self, envelope_id: int):
        """Select envelope"""
        return self.cli.execute(f"envelope.select {envelope_id}")
    
    # ============================================================
    # UI STATE OPERATIONS
    # ============================================================
    
    def set_show_implicit(self, value: bool):
        """Set show_implicit flag"""
        val_str = "true" if value else "false"
        return self.cli.execute(f"show_implicit.set {val_str}")
    
    def show_state(self):
        """Show current state"""
        return self.cli.execute("state.show")
    
    # ============================================================
    # LEGACY COMPATIBILITY
    # 
    # Ezek a metódusok a régi GUI-hoz kellenek.
    # Ugyanúgy CLI parancsokat küldenek.
    # ============================================================
    
    def get_current_track_id(self):
        """Get current track ID from UI state"""
        return self.database.ui_state.track_id
    
    def get_current_segment_id(self):
        """Get current segment ID from UI state"""
        return self.database.ui_state.segment_id
    
    def get_selected_channels(self):
        """Get selected channels from UI state"""
        return self.database.ui_state.selected_channels
    
    def get_filter_state(self):
        """Get filter state from UI state"""
        return {
            "rowtype": self.database.ui_state.selected_rowtype,
            "elements": self.database.ui_state.selected_elements
        }
    
    def get_show_implicit(self):
        """Get show_implicit flag"""
        return self.database.ui_state.show_implicit
    
    # ============================================================
    # DIRECT QUERY METHODS (read-only, no commands needed)
    # ============================================================
    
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
    
    def query_channels(self, track_id: int):
        """Query channels (read-only)"""
        return self.track_query.get_channels(track_id)
    
    def query_rowtype_elements(self, track_id: int, channel: int, rowtype: str, show_implicit: bool = False):
        """Query rowtype elements (read-only)"""
        return self.track_query.get_rowtype_elements(
            track_id, channel, rowtype, show_implicit
        )
    
    def query_presets(self):
        """Query presets (read-only)"""
        return self.sql_db.query(
            "SELECT preset_name, category FROM segment_preset ORDER BY category, preset_name"
        )
    
    def query_envelopes(self, track_id: int):
        """Query envelopes (read-only)"""
        return self.sql_db.query(
            "SELECT envelope_id, envelope_type, instrument_id FROM envelope WHERE track_id = ?",
            (track_id,)
        )
    
    def query_events(self, track_id: int, channel: int, rowtype: str, elements: list):
        """Query events (read-only) - complex query"""
        # TODO: Implement based on track_query service
        pass
    
    # ============================================================
    # ADDITIONAL GUI HELPERS
    # ============================================================
    
    def refresh_timeline(self):
        """Refresh timeline view - no-op for CLI"""
        # GUI trigger, CLI doesn't need this
        pass
    
    def refresh_segment_view(self):
        """Refresh segment view - no-op for CLI"""
        # GUI trigger, CLI doesn't need this
        pass
    
    def update_filter_panel(self):
        """Update filter panel - no-op for CLI"""
        # GUI trigger, CLI doesn't need this
        pass
