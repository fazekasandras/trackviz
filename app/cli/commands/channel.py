# AUTO-GENERATED FROM _legacy_all.py
# STEP 2 – command split

from typing import List, Optional
from trackviz.app.cli.engine import Command, CLIContext, CommandResult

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
