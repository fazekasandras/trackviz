# gui_adapter.py
"""
GUI Adapter - Compatibility Layer

Biztosítja hogy a régi TrackVizGUI kompatibilis legyen
az új CLI-driven architektúrával.

Használat:
    gui = TrackVizGUI(database, controller=None)
    adapter = GUIAdapter(gui, cli_engine)
    gui.controller = adapter
"""

from trackviz.app.cli.engine import CLIEngineV2


class GUIAdapter:
    """
    Adapter a régi GUI és az új CLI között
    
    Ez az osztály "megtéveszti" a régi GUI-t,
    mintha még a régi controller lenne,
    de valójában CLI parancsokat hajt végre.
    """
    
    def __init__(self, gui, cli_engine: CLIEngineV2):
        self.gui = gui
        self.cli = cli_engine
        
        # CLI output callback
        self.cli.set_output_callback(self._on_cli_output)
    
    # ============================================================
    # CLI ACCESS (ez kell a régi GUI-nak)
    # ============================================================
    
    def get_cli(self):
        """Return CLI engine (required by old GUI)"""
        return self.cli
    
    def set_cli(self, cli):
        """Set CLI engine (compatibility)"""
        self.cli = cli
    
    # ============================================================
    # OUTPUT HANDLING
    # ============================================================
    
    def _on_cli_output(self, message: str):
        """Route CLI output to GUI console"""
        # Try multiple possible console widget names
        if hasattr(self.gui, 'cli_output'):
            if hasattr(self.gui.cli_output, 'insert'):
                # Text widget
                self.gui.cli_output.insert('end', message + '\n')
                self.gui.cli_output.see('end')
            elif hasattr(self.gui.cli_output, 'append'):
                # Custom widget with append
                self.gui.cli_output.append(message)
        
        elif hasattr(self.gui, 'console'):
            if hasattr(self.gui.console, 'insert'):
                self.gui.console.insert('end', message + '\n')
                self.gui.console.see('end')
            elif hasattr(self.gui.console, 'append'):
                self.gui.console.append(message)
    
    # ============================================================
    # LEGACY CONTROLLER METHODS
    # ============================================================
    
    def load_track(self, filepath: str):
        """Load track via CLI"""
        result = self.cli.execute(f"track.load {filepath}")
        return result.success
    
    def select_segment(self, segment_id: int):
        """Select segment via CLI"""
        result = self.cli.execute(f"segment.select {segment_id}")
        return result.success
    
    def normalize_segment(self):
        """Normalize segment via CLI"""
        result = self.cli.execute("segment.normalize")
        return result.success
    
    def add_segment_point(self, time_ms: float, value: float, interp: str = "linear"):
        """Add segment point via CLI"""
        result = self.cli.execute(f"segment.add_point {time_ms} {value} {interp}")
        return result.success
    
    def delete_segment_point(self, point_id: int):
        """Delete segment point via CLI"""
        result = self.cli.execute(f"segment.delete_point {point_id}")
        return result.success
    
    def select_channels(self, channels: list):
        """Select channels via CLI"""
        ch_str = " ".join(str(ch) for ch in channels)
        result = self.cli.execute(f"channel.select {ch_str}")
        return result.success
    
    def set_filter(self, rowtype: str, elements: list):
        """Set filter via CLI"""
        elem_str = " ".join(str(e) for e in elements)
        result = self.cli.execute(f"filter.set {rowtype} {elem_str}")
        return result.success
    
    # ============================================================
    # STATE QUERIES
    # ============================================================
    
    def get_current_track_id(self):
        """Get current track ID"""
        return self.cli.get_state().track_id
    
    def get_current_segment_id(self):
        """Get current segment ID"""
        return self.cli.get_state().segment_id
    
    def get_selected_channels(self):
        """Get selected channels"""
        return self.cli.get_state().selected_channels
    
    def get_filter_state(self):
        """Get filter state"""
        state = self.cli.get_state()
        return {
            "rowtype": state.selected_rowtype,
            "elements": state.selected_elements
        }
    
    # ============================================================
    # PASSTHROUGH (for methods we don't intercept)
    # ============================================================
    
    def __getattr__(self, name):
        """
        Fallback: ha nem találjuk a metódust itt,
        próbáljuk meg CLI parancsként végrehajtani.
        """
        # Ha van ilyen CLI parancs, használjuk azt
        if self.cli.registry.get(name):
            def command_wrapper(*args):
                cmd = f"{name} {' '.join(str(a) for a in args)}"
                result = self.cli.execute(cmd)
                return result.success
            return command_wrapper
        
        # Egyébként nincs ilyen
        raise AttributeError(f"'{type(self).__name__}' object has no attribute '{name}'")
