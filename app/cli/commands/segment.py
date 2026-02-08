# AUTO-GENERATED FROM _legacy_all.py
# STEP 2 – command split

from typing import List, Optional
from trackviz.app.cli.engine import Command, CLIContext, CommandResult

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
