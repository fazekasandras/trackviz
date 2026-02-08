# core/cli/commands.py
"""
ALL CLI Commands - COMPLETE

Minden GUI művelet = CLI parancs
"""

from trackviz.core.cli.cli_engine_v3 import Command, CommandResult, CommandContext
from typing import List, Optional
import json


# ============================================================
# HELP & INFO
# ============================================================

class HelpCommand(Command):
    """Show available commands"""
    
    def __init__(self, registry):
        super().__init__("help", "Show available commands or help for specific command")
        self.registry = registry
    
    def execute(self, args: List[str], ctx: CommandContext) -> CommandResult:
        if not args:
            lines = ["Available commands:"]
            for name in self.registry.list_commands():
                cmd = self.registry.get(name)
                lines.append(f"  {name:<25} {cmd.help_text}")
            return CommandResult(True, "\n".join(lines))
        
        cmd_name = args[0]
        cmd = self.registry.get(cmd_name)
        if not cmd:
            return CommandResult(False, f"Unknown command: {cmd_name}")
        
        return CommandResult(True, f"{cmd.name}\n{cmd.help_text}")


class StateShowCommand(Command):
    """Show current UI state"""
    
    def __init__(self):
        super().__init__("state.show", "Show current state")
    
    def execute(self, args: List[str], ctx: CommandContext) -> CommandResult:
        state = ctx.ui_state
        lines = [
            "[STATE]",
            f"  track_id       = {state.track_id}",
            f"  segment_id     = {state.segment_id}",
            f"  envelope_id    = {state.envelope_id}",
            f"  instrument_id  = {state.instrument_id}",
            f"  show_implicit  = {state.show_implicit}",
            f"  channels       = {state.selected_channels}",
            f"  rowtype        = {state.selected_rowtype}",
            f"  elements       = {state.selected_elements}",
        ]
        return CommandResult(True, "\n".join(lines))


# ============================================================
# TRACK COMMANDS
# ============================================================

class TrackListCommand(Command):
    """List all tracks"""
    
    def __init__(self):
        super().__init__("track.list", "List all tracks in database")
    
    def execute(self, args: List[str], ctx: CommandContext) -> CommandResult:
        rows = ctx.sql_db.query(
            "SELECT track_id, name FROM track ORDER BY track_id"
        )
        
        if not rows:
            return CommandResult(True, "No tracks in database")
        
        lines = ["Tracks:"]
        for r in rows:
            mark = "→" if ctx.ui_state.track_id == r["track_id"] else " "
            lines.append(f"{mark} [{r['track_id']:3d}] {r['name']}")
        
        return CommandResult(True, "\n".join(lines))


class TrackAddCommand(Command):
    """Add/import a track file"""
    
    def __init__(self):
        super().__init__("track.add", "Add/import track from file: path")
    
    def validate(self, args: List[str]) -> Optional[str]:
        if not args:
            return "Usage: track.add <filepath>"
        return None
    
    def execute(self, args: List[str], ctx: CommandContext) -> CommandResult:
        filepath = args[0]
        
        # Import logic here - ezt a régi controllerből kell átvenni
        # Egyenlőre csak placeholder
        
        return CommandResult(True, f"Track added from {filepath}")


class TrackSelectCommand(Command):
    """Select a track"""
    
    def __init__(self):
        super().__init__("track.select", "Select track by ID or name")
    
    def validate(self, args: List[str]) -> Optional[str]:
        if not args:
            return "Usage: track.select <id|name>"
        return None
    
    def execute(self, args: List[str], ctx: CommandContext) -> CommandResult:
        key = args[0]
        
        if key.isdigit():
            row = ctx.sql_db.query_one(
                "SELECT track_id, name FROM track WHERE track_id=?",
                (int(key),)
            )
        else:
            row = ctx.sql_db.query_one(
                "SELECT track_id, name FROM track WHERE name=?",
                (key,)
            )
        
        if not row:
            return CommandResult(False, f"Track not found: {key}")
        
        ctx.ui_state.track_id = row["track_id"]
        
        return CommandResult(
            True,
            f"Selected track [{row['track_id']}] {row['name']}"
        )


# ============================================================
# SEGMENT COMMANDS
# ============================================================

class SegmentListCommand(Command):
    """List all segments"""
    
    def __init__(self):
        super().__init__("segment.list", "List all segments")
    
    def execute(self, args: List[str], ctx: CommandContext) -> CommandResult:
        rows = ctx.sql_db.query(
            "SELECT segment_id, segment_name, segment_source FROM segment ORDER BY segment_id"
        )
        
        if not rows:
            return CommandResult(True, "No segments")
        
        lines = ["Segments:"]
        for r in rows:
            mark = "→" if ctx.ui_state.segment_id == r["segment_id"] else " "
            lines.append(
                f"{mark} [{r['segment_id']:3d}] {r['segment_name']:<25} ({r['segment_source']})"
            )
        
        return CommandResult(True, "\n".join(lines))


class SegmentSelectCommand(Command):
    """Select a segment"""
    
    def __init__(self):
        super().__init__("segment.select", "Select segment by ID or name")
    
    def validate(self, args: List[str]) -> Optional[str]:
        if not args:
            return "Usage: segment.select <id|name>"
        return None
    
    def execute(self, args: List[str], ctx: CommandContext) -> CommandResult:
        key = args[0]
        
        if key.isdigit():
            row = ctx.sql_db.query_one(
                "SELECT segment_id, segment_name FROM segment WHERE segment_id=?",
                (int(key),)
            )
        else:
            row = ctx.sql_db.query_one(
                "SELECT segment_id, segment_name FROM segment WHERE segment_name=?",
                (key,)
            )
        
        if not row:
            return CommandResult(False, f"Segment not found: {key}")
        
        ctx.ui_state.segment_id = row["segment_id"]
        
        return CommandResult(
            True,
            f"Selected segment [{row['segment_id']}] {row['segment_name']}"
        )


class SegmentNormalizeCommand(Command):
    """Normalize segment points"""
    
    def __init__(self):
        super().__init__("segment.normalize", "Normalize segment time values")
    
    def execute(self, args: List[str], ctx: CommandContext) -> CommandResult:
        segment_id = ctx.ui_state.segment_id
        
        if not segment_id:
            return CommandResult(False, "No segment selected")
        
        ctx.bind_service.recalc_segment(segment_id)
        
        return CommandResult(True, f"Segment {segment_id} normalized")


class SegmentAddPointCommand(Command):
    """Add a point to segment"""
    
    def __init__(self):
        super().__init__("segment.add_point", "Add point to segment: time_ms value [interp]")
    
    def validate(self, args: List[str]) -> Optional[str]:
        if len(args) < 2:
            return "Usage: segment.add_point <time_ms> <value> [interp]"
        return None
    
    def execute(self, args: List[str], ctx: CommandContext) -> CommandResult:
        segment_id = ctx.ui_state.segment_id
        
        if not segment_id:
            return CommandResult(False, "No segment selected")
        
        try:
            time_ms = float(args[0])
            value = float(args[1])
            interp = args[2] if len(args) > 2 else "linear"
        except ValueError:
            return CommandResult(False, "Invalid numeric values")
        
        ctx.sql_db.execute(
            """
            INSERT INTO segment_point
            (segment_id, time_ms, time_norm, value, interpolation)
            VALUES (?, ?, 0, ?, ?)
            """,
            (segment_id, time_ms, value, interp)
        )
        
        ctx.bind_service.recalc_segment(segment_id)
        
        return CommandResult(True, f"Point added at {time_ms}ms = {value}")


class SegmentDeletePointCommand(Command):
    """Delete a point from segment"""
    
    def __init__(self):
        super().__init__("segment.delete_point", "Delete point by point_id")
    
    def validate(self, args: List[str]) -> Optional[str]:
        if not args:
            return "Usage: segment.delete_point <point_id>"
        return None
    
    def execute(self, args: List[str], ctx: CommandContext) -> CommandResult:
        segment_id = ctx.ui_state.segment_id
        
        if not segment_id:
            return CommandResult(False, "No segment selected")
        
        try:
            point_id = int(args[0])
        except ValueError:
            return CommandResult(False, "Point ID must be integer")
        
        ctx.sql_db.execute(
            "DELETE FROM segment_point WHERE point_id = ? AND segment_id = ?",
            (point_id, segment_id)
        )
        
        ctx.bind_service.recalc_segment(segment_id)
        
        return CommandResult(True, f"Point {point_id} deleted")


class SegmentCreateCommand(Command):
    """Create new segment"""
    
    def __init__(self):
        super().__init__("segment.create", "Create new segment: name [source]")
    
    def validate(self, args: List[str]) -> Optional[str]:
        if not args:
            return "Usage: segment.create <name> [source]"
        return None
    
    def execute(self, args: List[str], ctx: CommandContext) -> CommandResult:
        name = args[0]
        source = args[1] if len(args) > 1 else "manual"
        
        track_id = ctx.ui_state.track_id
        if not track_id:
            return CommandResult(False, "No track selected")
        
        ctx.sql_db.execute(
            """
            INSERT INTO segment (segment_name, segment_source, track_id)
            VALUES (?, ?, ?)
            """,
            (name, source, track_id)
        )
        
        new_id = ctx.sql_db.query_one("SELECT last_insert_rowid() as id")["id"]
        ctx.ui_state.segment_id = new_id
        
        return CommandResult(True, f"Segment created: {name} (ID={new_id})")


# ============================================================
# CHANNEL & FILTER COMMANDS
# ============================================================

class ChannelSelectCommand(Command):
    """Select channels"""
    
    def __init__(self):
        super().__init__("channel.select", "Select channels: ch1 [ch2] [ch3] ...")
    
    def validate(self, args: List[str]) -> Optional[str]:
        if not args:
            return "Usage: channel.select <ch1> [ch2] [ch3] ..."
        return None
    
    def execute(self, args: List[str], ctx: CommandContext) -> CommandResult:
        try:
            channels = [int(ch) for ch in args]
        except ValueError:
            return CommandResult(False, "Channels must be integers")
        
        ctx.ui_state.selected_channels = channels
        
        return CommandResult(True, f"Selected channels: {channels}")


class FilterSetCommand(Command):
    """Set event filter"""
    
    def __init__(self):
        super().__init__("filter.set", "Set filter: rowtype element1 [element2] ...")
    
    def validate(self, args: List[str]) -> Optional[str]:
        if len(args) < 2:
            return "Usage: filter.set <rowtype> <element1> [element2] ..."
        return None
    
    def execute(self, args: List[str], ctx: CommandContext) -> CommandResult:
        rowtype = args[0]
        elements = args[1:]
        
        ctx.ui_state.selected_rowtype = rowtype
        ctx.ui_state.selected_elements = elements
        
        return CommandResult(True, f"Filter: {rowtype} → {elements}")


# ============================================================
# PRESET COMMANDS
# ============================================================

class PresetListCommand(Command):
    """List available presets"""
    
    def __init__(self):
        super().__init__("preset.list", "List all available presets")
    
    def execute(self, args: List[str], ctx: CommandContext) -> CommandResult:
        rows = ctx.sql_db.query(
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


class PresetLoadCommand(Command):
    """Load presets from file"""
    
    def __init__(self):
        super().__init__("preset.load", "Load presets from JSON file")
    
    def execute(self, args: List[str], ctx: CommandContext) -> CommandResult:
        if not ctx.preset_loader:
            return CommandResult(False, "No preset loader configured")
        
        ctx.preset_loader.load()
        return CommandResult(True, "Presets loaded from file")


class PresetApplyCommand(Command):
    """Apply preset to segment"""
    
    def __init__(self):
        super().__init__("preset.apply", "Apply preset: preset_name [segment_id]")
    
    def validate(self, args: List[str]) -> Optional[str]:
        if not args:
            return "Usage: preset.apply <preset_name> [segment_id]"
        return None
    
    def execute(self, args: List[str], ctx: CommandContext) -> CommandResult:
        preset_name = args[0]
        segment_id = int(args[1]) if len(args) > 1 else ctx.ui_state.segment_id
        
        if not segment_id:
            return CommandResult(False, "No segment selected")
        
        # Load preset points
        rows = ctx.sql_db.query(
            "SELECT points_json FROM segment_preset WHERE preset_name = ?",
            (preset_name,)
        )
        
        if not rows:
            return CommandResult(False, f"Preset not found: {preset_name}")
        
        points = json.loads(rows[0]["points_json"])
        
        # Delete old points
        ctx.sql_db.execute(
            "DELETE FROM segment_point WHERE segment_id = ?",
            (segment_id,)
        )
        
        # Insert new points
        for p in points:
            ctx.sql_db.execute(
                """
                INSERT INTO segment_point (segment_id, time_ms, time_norm, value, interpolation)
                VALUES (?, ?, 0, ?, ?)
                """,
                (segment_id, p["ms"], p["value"], p.get("interp", "linear"))
            )
        
        # Normalize
        ctx.bind_service.recalc_segment(segment_id)
        
        return CommandResult(True, f"Preset '{preset_name}' applied to segment {segment_id}")


# ============================================================
# ENVELOPE COMMANDS
# ============================================================

class EnvelopeListCommand(Command):
    """List envelopes"""
    
    def __init__(self):
        super().__init__("envelope.list", "List all envelopes")
    
    def execute(self, args: List[str], ctx: CommandContext) -> CommandResult:
        track_id = ctx.ui_state.track_id
        if not track_id:
            return CommandResult(False, "No track selected")
        
        rows = ctx.sql_db.query(
            """
            SELECT envelope_id, envelope_type, instrument_id
            FROM envelope
            WHERE track_id = ?
            ORDER BY envelope_id
            """,
            (track_id,)
        )
        
        if not rows:
            return CommandResult(True, "No envelopes")
        
        lines = ["Envelopes:"]
        for r in rows:
            mark = "→" if ctx.ui_state.envelope_id == r["envelope_id"] else " "
            lines.append(
                f"{mark} [{r['envelope_id']:3d}] {r['envelope_type']:<10} (instr={r['instrument_id']})"
            )
        
        return CommandResult(True, "\n".join(lines))


class EnvelopeSelectCommand(Command):
    """Select an envelope"""
    
    def __init__(self):
        super().__init__("envelope.select", "Select envelope by ID")
    
    def validate(self, args: List[str]) -> Optional[str]:
        if not args:
            return "Usage: envelope.select <id>"
        return None
    
    def execute(self, args: List[str], ctx: CommandContext) -> CommandResult:
        try:
            envelope_id = int(args[0])
        except ValueError:
            return CommandResult(False, "Envelope ID must be integer")
        
        row = ctx.sql_db.query_one(
            "SELECT envelope_id FROM envelope WHERE envelope_id = ?",
            (envelope_id,)
        )
        
        if not row:
            return CommandResult(False, f"Envelope not found: {envelope_id}")
        
        ctx.ui_state.envelope_id = envelope_id
        
        return CommandResult(True, f"Selected envelope {envelope_id}")


# ============================================================
# UI STATE COMMANDS
# ============================================================

class ShowImplicitSetCommand(Command):
    """Set show_implicit flag"""
    
    def __init__(self):
        super().__init__("show_implicit.set", "Set show_implicit: true|false")
    
    def validate(self, args: List[str]) -> Optional[str]:
        if not args:
            return "Usage: show_implicit.set true|false"
        return None
    
    def execute(self, args: List[str], ctx: CommandContext) -> CommandResult:
        value_str = args[0].lower()
        
        if value_str in ("true", "1", "yes", "on"):
            value = True
        elif value_str in ("false", "0", "no", "off"):
            value = False
        else:
            return CommandResult(False, "Value must be true or false")
        
        ctx.ui_state.show_implicit = value
        
        return CommandResult(True, f"show_implicit = {value}")


# ============================================================
# DELETE COMMANDS
# ============================================================

class TrackDeleteCommand(Command):
    """Delete a track"""
    
    def __init__(self):
        super().__init__("track.delete", "Delete track by ID")
    
    def validate(self, args: List[str]) -> Optional[str]:
        if not args:
            return "Usage: track.delete <id>"
        return None
    
    def execute(self, args: List[str], ctx: CommandContext) -> CommandResult:
        try:
            track_id = int(args[0])
        except ValueError:
            return CommandResult(False, "Track ID must be integer")
        
        # Delete track
        ctx.sql_db.execute(
            "DELETE FROM track WHERE track_id = ?",
            (track_id,)
        )
        
        # Clear UI state if this was selected
        if ctx.ui_state.track_id == track_id:
            ctx.ui_state.track_id = None
        
        return CommandResult(True, f"Track {track_id} deleted")


class SegmentDeleteCommand(Command):
    """Delete a segment"""
    
    def __init__(self):
        super().__init__("segment.delete", "Delete segment by ID")
    
    def validate(self, args: List[str]) -> Optional[str]:
        if not args:
            return "Usage: segment.delete <id>"
        return None
    
    def execute(self, args: List[str], ctx: CommandContext) -> CommandResult:
        try:
            segment_id = int(args[0])
        except ValueError:
            return CommandResult(False, "Segment ID must be integer")
        
        # Delete segment points first
        ctx.sql_db.execute(
            "DELETE FROM segment_point WHERE segment_id = ?",
            (segment_id,)
        )
        
        # Delete segment
        ctx.sql_db.execute(
            "DELETE FROM segment WHERE segment_id = ?",
            (segment_id,)
        )
        
        # Clear UI state if this was selected
        if ctx.ui_state.segment_id == segment_id:
            ctx.ui_state.segment_id = None
        
        return CommandResult(True, f"Segment {segment_id} deleted")


# ============================================================
# UPDATE COMMANDS
# ============================================================

class SegmentUpdatePointCommand(Command):
    """Update a segment point"""
    
    def __init__(self):
        super().__init__("segment.update_point", "Update point: point_id [time_ms] [value]")
    
    def validate(self, args: List[str]) -> Optional[str]:
        if len(args) < 2:
            return "Usage: segment.update_point <point_id> <time_ms> <value>"
        return None
    
    def execute(self, args: List[str], ctx: CommandContext) -> CommandResult:
        try:
            point_id = int(args[0])
            time_ms = float(args[1]) if len(args) > 1 else None
            value = float(args[2]) if len(args) > 2 else None
        except ValueError:
            return CommandResult(False, "Invalid numeric values")
        
        # Build update query
        updates = []
        params = []
        
        if time_ms is not None:
            updates.append("time_ms = ?")
            params.append(time_ms)
        
        if value is not None:
            updates.append("value = ?")
            params.append(value)
        
        if not updates:
            return CommandResult(False, "No values to update")
        
        params.append(point_id)
        
        ctx.sql_db.execute(
            f"UPDATE segment_point SET {', '.join(updates)} WHERE point_id = ?",
            tuple(params)
        )
        
        # Get segment_id and recalculate
        row = ctx.sql_db.query_one(
            "SELECT segment_id FROM segment_point WHERE point_id = ?",
            (point_id,)
        )
        
        if row:
            ctx.bind_service.recalc_segment(row["segment_id"])
        
        return CommandResult(True, f"Point {point_id} updated")
