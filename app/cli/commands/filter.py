# AUTO-GENERATED FROM _legacy_all.py
# STEP 2 – command split

from typing import List, Optional
from trackviz.app.cli.engine import Command, CLIContext, CommandResult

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
