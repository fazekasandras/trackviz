"""
DEPRECATED MODULE ⚠️

This file is kept ONLY for historical reference.
All commands have been migrated to:
    app/cli/commands/*.py

DO NOT IMPORT THIS FILE IN NEW CODE.
Scheduled for removal after refactor stabilization.
"""

# cli_commands.py
"""
CLI Commands Implementation

Minden parancs külön osztály a Command pattern szerint.
"""

from trackviz.app.cli.engine import Command, CommandResult, CLIContext, StateChangeEvent
from typing import List, Optional


class HelpCommand(Command):
    """Show available commands or help for specific command"""
    
    def __init__(self, registry):
        super().__init__("help", "Show available commands")
        self.registry = registry
    
    def execute(self, args: List[str], context: CLIContext) -> CommandResult:
        if not args:
            # List all commands
            lines = ["Available commands:"]
            for name in self.registry.list_commands():
                cmd = self.registry.get(name)
                lines.append(f"  {name:<20} {cmd.description}")
            return CommandResult(True, "\n".join(lines))
        
        # Show help for specific command
        cmd_name = args[0]
        cmd = self.registry.get(cmd_name)
        if not cmd:
            return CommandResult(False, f"Unknown command: {cmd_name}")
        
        return CommandResult(True, cmd.get_help())


class StateShowCommand(Command):
    """Show current application state"""
    
    def __init__(self):
        super().__init__("state.show", "Show current state")
    
    def execute(self, args: List[str], context: CLIContext) -> CommandResult:
        state = context.state
        lines = [
            "[STATE]",
            f"  track_id       = {state.track_id} ({state.track_name})",
            f"  segment_id     = {state.segment_id} ({state.segment_name})",
            f"  envelope_id    = {state.envelope_id}",
            f"  instrument_id  = {state.instrument_id}",
            f"  show_implicit  = {state.show_implicit}",
            f"  channels       = {state.selected_channels}",
            f"  rowtype        = {state.selected_rowtype}",
            f"  elements       = {state.selected_elements}",
        ]
        return CommandResult(True, "\n".join(lines))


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


class SegmentListCommand(Command):
    """List all segments"""
    
    def __init__(self):
        super().__init__("segment.list", "List all segments")
    
    def execute(self, args: List[str], context: CLIContext) -> CommandResult:
        rows = context.sql_db.query(
            "SELECT segment_id, segment_name, segment_source FROM segment"
        )
        
        if not rows:
            return CommandResult(True, "No segments.")
        
        lines = ["Segments:"]
        for r in rows:
            mark = "→" if context.state.segment_id == r["segment_id"] else " "
            lines.append(
                f"{mark} [{r['segment_id']:3d}] {r['segment_name']:<20} ({r['segment_source']})"
            )
        
        return CommandResult(True, "\n".join(lines))


class SegmentSelectCommand(Command):
    """Select a segment by ID or name"""
    
    def __init__(self):
        super().__init__("segment.select", "Select segment")
    
    def validate(self, args: List[str]) -> Optional[str]:
        if not args:
            return "Usage: segment.select <id|name>"
        return None
    
    def execute(self, args: List[str], context: CLIContext) -> CommandResult:
        key = args[0]
        
        # Try by ID first
        if key.isdigit():
            row = context.sql_db.query_one(
                "SELECT segment_id, segment_name FROM segment WHERE segment_id=?",
                (int(key),)
            )
        else:
            # Try by name
            row = context.sql_db.query_one(
                "SELECT segment_id, segment_name FROM segment WHERE segment_name=?",
                (key,)
            )
        
        if not row:
            return CommandResult(False, f"Segment not found: {key}")
        
        # Update state
        context.state.segment_id = row["segment_id"]
        context.state.segment_name = row["segment_name"]
        
        # Notify observers
        context.state.notify(StateChangeEvent.SEGMENT_SELECTED, {
            "segment_id": row["segment_id"],
            "segment_name": row["segment_name"]
        })
        
        return CommandResult(
            True, 
            f"Selected segment [{row['segment_id']}] {row['segment_name']}"
        )


class SegmentNormalizeCommand(Command):
    """Normalize segment points (recalculate time_norm)"""
    
    def __init__(self):
        super().__init__("segment.normalize", "Normalize segment time values")
    
    def execute(self, args: List[str], context: CLIContext) -> CommandResult:
        if not context.state.segment_id:
            return CommandResult(False, "No segment selected")
        
        segment_id = context.state.segment_id
        
        # Call bind service
        context.bind_service.recalc_segment(segment_id)
        
        # Notify
        context.state.notify(StateChangeEvent.SEGMENT_MODIFIED, {
            "segment_id": segment_id,
            "operation": "normalize"
        })
        
        return CommandResult(True, f"Segment {segment_id} normalized")


class ChannelSelectCommand(Command):
    """Select channels for filtering"""
    
    def __init__(self):
        super().__init__("channel.select", "Select channels")
    
    def validate(self, args: List[str]) -> Optional[str]:
        if not args:
            return "Usage: channel.select <ch1> [ch2] [ch3] ..."
        return None
    
    def execute(self, args: List[str], context: CLIContext) -> CommandResult:
        try:
            channels = [int(ch) for ch in args]
        except ValueError:
            return CommandResult(False, "Channels must be integers")
        
        # Update state
        context.state.selected_channels = channels
        
        # Notify
        context.state.notify(StateChangeEvent.CHANNEL_CHANGED, {
            "channels": channels
        })
        
        return CommandResult(True, f"Selected channels: {channels}")


class FilterSetCommand(Command):
    """Set event filter parameters"""
    
    def __init__(self):
        super().__init__("filter.set", "Set event filter")
    
    def validate(self, args: List[str]) -> Optional[str]:
        if len(args) < 2:
            return "Usage: filter.set <rowtype> <element1> [element2] ..."
        return None
    
    def execute(self, args: List[str], context: CLIContext) -> CommandResult:
        rowtype = args[0]
        elements = args[1:]
        
        # Update state
        context.state.selected_rowtype = rowtype
        context.state.selected_elements = elements
        
        # Notify
        context.state.notify(StateChangeEvent.FILTER_CHANGED, {
            "rowtype": rowtype,
            "elements": elements
        })
        
        return CommandResult(
            True, 
            f"Filter: {rowtype} → {elements}"
        )


# ============================================================
# SEGMENT MANIPULATION COMMANDS
# ============================================================

class SegmentAddPointCommand(Command):
    """Add a point to segment"""
    
    def __init__(self):
        super().__init__("segment.add_point", "Add point to segment")
    
    def validate(self, args: List[str]) -> Optional[str]:
        if len(args) < 2:
            return "Usage: segment.add_point <time_ms> <value> [interp]"
        return None
    
    def execute(self, args: List[str], context: CLIContext) -> CommandResult:
        if not context.state.segment_id:
            return CommandResult(False, "No segment selected")
        
        try:
            time_ms = float(args[0])
            value = float(args[1])
            interp = args[2] if len(args) > 2 else "linear"
        except ValueError:
            return CommandResult(False, "Invalid numeric values")
        
        # Insert point
        context.sql_db.execute(
            """
            INSERT INTO segment_point
            (segment_id, time_ms, time_norm, value, interpolation)
            VALUES (?, ?, 0, ?, ?)
            """,
            (context.state.segment_id, time_ms, value, interp)
        )
        
        # Recalculate
        context.bind_service.recalc_segment(context.state.segment_id)
        
        # Notify
        context.state.notify(StateChangeEvent.SEGMENT_MODIFIED, {
            "segment_id": context.state.segment_id,
            "operation": "add_point"
        })
        
        return CommandResult(True, f"Point added at {time_ms}ms = {value}")


class SegmentDeletePointCommand(Command):
    """Delete a point from segment"""
    
    def __init__(self):
        super().__init__("segment.delete_point", "Delete point from segment")
    
    def validate(self, args: List[str]) -> Optional[str]:
        if not args:
            return "Usage: segment.delete_point <point_id>"
        return None
    
    def execute(self, args: List[str], context: CLIContext) -> CommandResult:
        if not context.state.segment_id:
            return CommandResult(False, "No segment selected")
        
        try:
            point_id = int(args[0])
        except ValueError:
            return CommandResult(False, "Point ID must be integer")
        
        # Delete
        context.sql_db.execute(
            "DELETE FROM segment_point WHERE point_id = ?",
            (point_id,)
        )
        
        # Recalculate
        context.bind_service.recalc_segment(context.state.segment_id)
        
        # Notify
        context.state.notify(StateChangeEvent.SEGMENT_MODIFIED, {
            "segment_id": context.state.segment_id,
            "operation": "delete_point"
        })
        
        return CommandResult(True, f"Point {point_id} deleted")


# ============================================================
# PRESET COMMANDS
# ============================================================

class PresetLoadCommand(Command):
    """Load presets from JSON file"""
    
    def __init__(self):
        super().__init__("preset.load", "Load segment presets")
    
    def execute(self, args: List[str], context: CLIContext) -> CommandResult:
        if not context.preset_loader:
            return CommandResult(False, "No preset loader configured")
        
        context.preset_loader.load()
        return CommandResult(True, "Presets loaded")


class PresetListCommand(Command):
    """List available presets"""
    
    def __init__(self):
        super().__init__("preset.list", "List available presets")
    
    def execute(self, args: List[str], context: CLIContext) -> CommandResult:
        rows = context.sql_db.query(
            """
            SELECT preset_name, category 
            FROM segment_preset 
            ORDER BY category, preset_name
            """
        )
        
        if not rows:
            return CommandResult(True, "No presets available")
        
        lines = ["Presets:"]
        current_category = None
        
        for r in rows:
            if r["category"] != current_category:
                current_category = r["category"]
                lines.append(f"\n  [{current_category}]")
            
            lines.append(f"    {r['preset_name']}")
        
        return CommandResult(True, "\n".join(lines))


class PresetApplyCommand(Command):
    """Apply preset to create new segment"""
    
    def __init__(self):
        super().__init__("preset.apply", "Apply preset to create segment")
    
    def validate(self, args: List[str]) -> Optional[str]:
        if not args:
            return "Usage: preset.apply <preset_name>"
        return None
    
    def execute(self, args: List[str], context: CLIContext) -> CommandResult:
        preset_name = args[0]
        
        # Get preset
        row = context.sql_db.query_one(
            "SELECT * FROM segment_preset WHERE preset_name = ?",
            (preset_name,)
        )
        
        if not row:
            return CommandResult(False, f"Preset not found: {preset_name}")
        
        # Create segment from preset
        # (implementation needed)
        
        return CommandResult(True, f"Applied preset: {preset_name}")
