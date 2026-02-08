# gui_patch_for_cli.py
"""
GUI Patch for CLI Architecture

Ez a fájl WRAPPER funkciókat tartalmaz a GUI-hoz.
Használd ha NEM akarod kicserélni a controller fájlt.

HASZNÁLAT:
1. Importáld a GUI elején:
   from gui_patch_for_cli import patch_controller

2. Hívd meg a controller létrehozása után:
   controller = ControllerCLI(...)
   controller = patch_controller(controller)

3. Kész! Most már működni fog a GUI.
"""


def patch_controller(controller):
    """
    Patch the controller with missing methods
    
    Ez hozzáadja a hiányzó metódusokat a controllerhez
    runtime-ban, hogy a GUI működjön.
    """
    
    # Ha már van benne get_all_tracks, nincs mit csinálni
    if hasattr(controller, 'get_all_tracks'):
        print("✅ Controller already has all required methods")
        return controller
    
    print("🔧 Patching controller with missing methods...")
    
    # ============================================================
    # TRACK METHODS
    # ============================================================
    
    def get_all_tracks(self):
        """Get all tracks - PATCHED"""
        return self.track_query.get_all_tracks()
    
    def get_track(self, track_id):
        """Get single track - PATCHED"""
        return self.sql_db.query_one(
            "SELECT * FROM track WHERE track_id = ?",
            (track_id,)
        )
    
    def get_current_track(self):
        """Get current track - PATCHED"""
        track_id = self.database.ui_state.track_id
        if not track_id:
            return None
        return get_track(self, track_id)
    
    # ============================================================
    # SEGMENT METHODS
    # ============================================================
    
    def get_all_segments(self):
        """Get all segments - PATCHED"""
        return self.sql_db.query(
            "SELECT segment_id, segment_name, segment_source FROM segment ORDER BY segment_id"
        )
    
    def get_segment(self, segment_id):
        """Get single segment - PATCHED"""
        return self.sql_db.query_one(
            "SELECT * FROM segment WHERE segment_id = ?",
            (segment_id,)
        )
    
    def get_segment_points(self, segment_id):
        """Get segment points - PATCHED"""
        return self.sql_db.query(
            "SELECT * FROM segment_point WHERE segment_id = ? ORDER BY time_ms",
            (segment_id,)
        )
    
    # ============================================================
    # ENVELOPE METHODS
    # ============================================================
    
    def get_all_envelopes(self, track_id):
        """Get all envelopes - PATCHED"""
        return self.sql_db.query(
            "SELECT envelope_id, envelope_type, instrument_id FROM envelope WHERE track_id = ?",
            (track_id,)
        )
    
    def get_envelope(self, envelope_id):
        """Get single envelope - PATCHED"""
        return self.sql_db.query_one(
            "SELECT * FROM envelope WHERE envelope_id = ?",
            (envelope_id,)
        )
    
    # ============================================================
    # PRESET METHODS
    # ============================================================
    
    def get_all_presets(self):
        """Get all presets - PATCHED"""
        return self.sql_db.query(
            "SELECT preset_name, category FROM segment_preset ORDER BY category, preset_name"
        )
    
    # ============================================================
    # REFRESH METHODS (no-op)
    # ============================================================
    
    def refresh_track_list(self):
        """Refresh track list - PATCHED (no-op)"""
        pass
    
    def refresh_segment_list(self):
        """Refresh segment list - PATCHED (no-op)"""
        pass
    
    def refresh_timeline(self):
        """Refresh timeline - PATCHED (no-op)"""
        pass
    
    def refresh_segment_view(self):
        """Refresh segment view - PATCHED (no-op)"""
        pass
    
    def refresh_all(self):
        """Refresh all - PATCHED (no-op)"""
        pass
    
    def update_filter_panel(self):
        """Update filter panel - PATCHED (no-op)"""
        pass
    
    # ============================================================
    # ADD METHODS TO CONTROLLER
    # ============================================================
    
    import types
    
    # Track methods
    controller.get_all_tracks = types.MethodType(get_all_tracks, controller)
    controller.get_track = types.MethodType(get_track, controller)
    controller.get_current_track = types.MethodType(get_current_track, controller)
    
    # Segment methods
    controller.get_all_segments = types.MethodType(get_all_segments, controller)
    controller.get_segment = types.MethodType(get_segment, controller)
    controller.get_segment_points = types.MethodType(get_segment_points, controller)
    
    # Envelope methods
    controller.get_all_envelopes = types.MethodType(get_all_envelopes, controller)
    controller.get_envelope = types.MethodType(get_envelope, controller)
    
    # Preset methods
    controller.get_all_presets = types.MethodType(get_all_presets, controller)
    
    # Refresh methods (no-op)
    controller.refresh_track_list = types.MethodType(refresh_track_list, controller)
    controller.refresh_segment_list = types.MethodType(refresh_segment_list, controller)
    controller.refresh_timeline = types.MethodType(refresh_timeline, controller)
    controller.refresh_segment_view = types.MethodType(refresh_segment_view, controller)
    controller.refresh_all = types.MethodType(refresh_all, controller)
    controller.update_filter_panel = types.MethodType(update_filter_panel, controller)
    
    print("✅ Controller patched successfully!")
    print("✅ Added methods:")
    print("   - get_all_tracks()")
    print("   - get_all_segments()")
    print("   - get_all_envelopes()")
    print("   - get_all_presets()")
    print("   - refresh_* (no-op)")
    
    return controller


# ============================================================
# ALTERNATIVE: Modify main.py
# ============================================================

def patch_main_example():
    """
    Example of how to use this patch in main.py
    """
    example_code = '''
# main_cli_v3.py - MÓDOSÍTVA

from gui_patch_for_cli import patch_controller  # ← ADD THIS

# ... existing code ...

# ------------ Controller létrehozása ------------
controller = ControllerCLI(
    database=db,
    sql_db=sql_db,
    track_query=track_query
)

# ------------ CLI injektálása Controllerbe ------------
controller.set_cli(cli_engine)

# ------------ PATCH CONTROLLER ------------
controller = patch_controller(controller)  # ← ADD THIS

# ------------ GUI indítása ------------
app = TrackVizGUI(
    database=db,
    controller=controller
)
    '''
    
    return example_code


if __name__ == "__main__":
    print("="*70)
    print("GUI PATCH FOR CLI ARCHITECTURE")
    print("="*70)
    print("\nUsage:")
    print("------")
    print(patch_main_example())
    print("\n" + "="*70)
