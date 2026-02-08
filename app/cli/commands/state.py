# AUTO-GENERATED FROM _legacy_all.py
# STEP 2 – command split

from typing import List, Optional
from trackviz.app.cli.engine import Command, CLIContext, CommandResult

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
