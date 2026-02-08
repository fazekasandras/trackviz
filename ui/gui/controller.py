# gui_controller_v2.py
"""
GUI Controller V2 - CLI-driven

A GUI már nem végez közvetlen műveleteket,
hanem parancsokat küld a CLI-nek.

A CLI state változásaira feliratkozik és frissíti a GUI-t.
"""

from trackviz.app.cli.engine import CLIEngineV2, StateChangeEvent


class GUIControllerV2:
    """
    GUI Controller CLI-alapú működéssel
    
    Responsibilities:
    - Translate GUI events to CLI commands
    - Subscribe to CLI state changes
    - Update GUI when state changes
    """
    
    def __init__(self, cli_engine: CLIEngineV2, gui_view):
        self.cli = cli_engine
        self.gui = gui_view
        
        # Subscribe to state changes
        self._subscribe_to_state_changes()
        
        # Set CLI output callback to GUI console
        self.cli.set_output_callback(self._on_cli_output)
    
    def _subscribe_to_state_changes(self):
        """Subscribe to all relevant state changes"""
        
        self.cli.subscribe(
            StateChangeEvent.TRACK_LOADED,
            self._on_track_loaded
        )
        
        self.cli.subscribe(
            StateChangeEvent.SEGMENT_SELECTED,
            self._on_segment_selected
        )
        
        self.cli.subscribe(
            StateChangeEvent.SEGMENT_MODIFIED,
            self._on_segment_modified
        )
        
        self.cli.subscribe(
            StateChangeEvent.CHANNEL_CHANGED,
            self._on_channel_changed
        )
        
        self.cli.subscribe(
            StateChangeEvent.FILTER_CHANGED,
            self._on_filter_changed
        )
    
    # ============================================================
    # STATE CHANGE HANDLERS (CLI → GUI)
    # ============================================================
    
    def _on_track_loaded(self, data):
        """Track was loaded - update GUI"""
        self.gui.update_track_info()
        self.gui.refresh_timeline()
        self.gui.status_bar.set("Track loaded: " + data.get("path", ""))
    
    def _on_segment_selected(self, data):
        """Segment was selected - update GUI"""
        self.gui.segment_panel.highlight(data["segment_id"])
        self.gui.timeline.show_segment(data["segment_id"])
        self.gui.status_bar.set(f"Segment: {data['segment_name']}")
    
    def _on_segment_modified(self, data):
        """Segment was modified - refresh display"""
        self.gui.timeline.refresh_segment(data["segment_id"])
        self.gui.status_bar.set(f"Segment modified: {data['operation']}")
    
    def _on_channel_changed(self, data):
        """Channel selection changed - update filters"""
        self.gui.filter_panel.update_channels(data["channels"])
        self.gui.timeline.refresh()
    
    def _on_filter_changed(self, data):
        """Filter changed - update display"""
        self.gui.filter_panel.update_filter(
            data["rowtype"],
            data["elements"]
        )
        self.gui.timeline.refresh()
    
    def _on_cli_output(self, message: str):
        """CLI output - show in console"""
        self.gui.console.append(message)
    
    # ============================================================
    # GUI EVENT HANDLERS (GUI → CLI)
    # ============================================================
    
    def on_track_load_clicked(self, filepath: str):
        """User clicked Load Track button"""
        result = self.cli.execute(f"track.load {filepath}")
        if not result.success:
            self.gui.show_error(result.message)
    
    def on_segment_clicked(self, segment_id: int):
        """User clicked on a segment"""
        self.cli.execute(f"segment.select {segment_id}")
    
    def on_channel_selected(self, channels: list):
        """User selected channels"""
        ch_str = " ".join(str(ch) for ch in channels)
        self.cli.execute(f"channel.select {ch_str}")
    
    def on_filter_changed(self, rowtype: str, elements: list):
        """User changed filter"""
        elem_str = " ".join(elements)
        self.cli.execute(f"filter.set {rowtype} {elem_str}")
    
    def on_point_add_clicked(self, time_ms: float, value: float):
        """User wants to add a point"""
        self.cli.execute(f"segment.add_point {time_ms} {value}")
    
    def on_point_delete_clicked(self, point_id: int):
        """User wants to delete a point"""
        self.cli.execute(f"segment.delete_point {point_id}")
    
    def on_normalize_clicked(self):
        """User clicked normalize button"""
        self.cli.execute("segment.normalize")
    
    def on_console_command(self, command: str):
        """User entered command in console"""
        result = self.cli.execute(command)
        # Output is automatically sent via callback
    
    def on_script_run(self, script_text: str):
        """User wants to run a script"""
        results = self.cli.execute_script(script_text)
        
        # Summary
        success_count = sum(1 for r in results if r.success)
        total = len(results)
        
        self.gui.status_bar.set(
            f"Script executed: {success_count}/{total} commands succeeded"
        )
    
    # ============================================================
    # DIRECT STATE QUERIES (for GUI initialization)
    # ============================================================
    
    def get_current_track_id(self) -> int:
        """Get current track ID"""
        return self.cli.get_state().track_id
    
    def get_current_segment_id(self) -> int:
        """Get current segment ID"""
        return self.cli.get_state().segment_id
    
    def get_selected_channels(self) -> list:
        """Get selected channels"""
        return self.cli.get_state().selected_channels.copy()
    
    def get_filter_state(self) -> dict:
        """Get current filter state"""
        state = self.cli.get_state()
        return {
            "rowtype": state.selected_rowtype,
            "elements": state.selected_elements.copy()
        }
