# AUTO-GENERATED FROM _legacy_all.py
# STEP 2 – command split

from typing import List, Optional
from trackviz.app.cli.engine import Command, CLIContext, CommandResult

class TrackListCommand(Command):
    """List all tracks in database"""
    
    def __init__(self):
        super().__init__("track.list", "List all tracks")
    
    def execute(self, args: List[str], context: CLIContext) -> CommandResult:
        rows = context.sql_db.query(
            "SELECT track_id, name FROM track ORDER BY track_id"
        )
        
        if not rows:
            return CommandResult(True, "No tracks in database.")
        
        lines = ["Tracks:"]
        for r in rows:
            mark = "→" if context.state.track_id == r["track_id"] else " "
            lines.append(f"{mark} [{r['track_id']:3d}] {r['name']}")
        
        return CommandResult(True, "\n".join(lines))

class TrackLoadCommand(Command):
    """Load a track from file"""
    
    def __init__(self):
        super().__init__("track.load", "Load track from file")
    
    def validate(self, args: List[str]) -> Optional[str]:
        if not args:
            return "Usage: track.load <filepath>"
        return None
    
    def execute(self, args: List[str], context: CLIContext) -> CommandResult:
        filepath = args[0]
        
        # Import track (ezt implementálni kell az import service-ben)
        # Itt most placeholder
        
        # Notify state change
        context.state.notify(StateChangeEvent.TRACK_LOADED, {
            "path": filepath
        })
        
        return CommandResult(True, f"Track loaded from {filepath}")
    
    def get_help(self) -> str:
        return """track.load <filepath>
        
Load a module file (.it, .mod, .xm) into the database.

Example:
  track.load /path/to/song.it
"""
