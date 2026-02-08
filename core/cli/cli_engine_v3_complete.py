# core/cli/cli_engine_v3.py
"""
CLI Engine v3 - Pure Command-Driven Architecture

MINDEN művelet CLI parancs.
GUI/Script/Controller → Command → CLI Engine → Execute
"""

from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass


@dataclass
class CommandResult:
    """Parancs eredmény"""
    success: bool
    message: str = ""
    data: Any = None
    
    def __str__(self):
        if self.success:
            return f"✓ {self.message}" if self.message else "✓ OK"
        return f"✗ {self.message}" if self.message else "✗ ERROR"


class Command:
    """Base Command class"""
    
    def __init__(self, name: str, help_text: str = ""):
        self.name = name
        self.help_text = help_text
    
    def execute(self, args: List[str], context: 'CommandContext') -> CommandResult:
        """Override this in subclass"""
        raise NotImplementedError(f"Command {self.name} not implemented")
    
    def validate(self, args: List[str]) -> Optional[str]:
        """Validate args, return error message or None"""
        return None


@dataclass
class CommandContext:
    """Command execution context - minden amit egy parancs használhat"""
    sql_db: Any
    bind_service: Any
    preset_loader: Any
    ui_state: Any  # Database.ui_state objektum
    
    # Output callback for GUI
    output_callback: Optional[Callable[[str], None]] = None
    
    def output(self, msg: str):
        """Send output to GUI or console"""
        if self.output_callback:
            self.output_callback(msg)
        else:
            print(msg)


class CommandRegistry:
    """Command registry"""
    
    def __init__(self):
        self.commands: Dict[str, Command] = {}
        self.aliases: Dict[str, str] = {}
    
    def register(self, command: Command, aliases: List[str] = None):
        """Register a command with optional aliases"""
        self.commands[command.name] = command
        
        if aliases:
            for alias in aliases:
                self.aliases[alias] = command.name
    
    def get(self, name: str) -> Optional[Command]:
        """Get command by name or alias"""
        # Check alias first
        if name in self.aliases:
            name = self.aliases[name]
        
        return self.commands.get(name)
    
    def list_commands(self) -> List[str]:
        """Get all command names (sorted)"""
        return sorted(self.commands.keys())


class CLIEngine:
    """
    Central CLI Engine
    
    All operations are commands:
    - GUI operations → commands
    - Script operations → commands
    - Direct CLI → commands
    """
    
    def __init__(self, sql_db, bind_service, preset_loader, ui_state):
        self.context = CommandContext(
            sql_db=sql_db,
            bind_service=bind_service,
            preset_loader=preset_loader,
            ui_state=ui_state
        )
        
        self.registry = CommandRegistry()
        self.history: List[str] = []
        
        # Register all built-in commands
        self._register_builtin_commands()
    
    def _register_builtin_commands(self):
        """Register all built-in commands"""
        from trackviz.core.cli.commands_complete import (
            HelpCommand,
            StateShowCommand,
            # Track
            TrackListCommand,
            TrackAddCommand,
            TrackSelectCommand,
            TrackDeleteCommand,
            # Segment
            SegmentListCommand,
            SegmentSelectCommand,
            SegmentNormalizeCommand,
            SegmentAddPointCommand,
            SegmentDeletePointCommand,
            SegmentDeleteCommand,
            SegmentUpdatePointCommand,
            SegmentCreateCommand,
            # Channel & Filter
            ChannelSelectCommand,
            FilterSetCommand,
            # Preset
            PresetListCommand,
            PresetLoadCommand,
            PresetApplyCommand,
            # Envelope
            EnvelopeListCommand,
            EnvelopeSelectCommand,
            # UI State
            ShowImplicitSetCommand,
        )
        
        # Register commands
        self.registry.register(HelpCommand(self.registry))
        self.registry.register(StateShowCommand())
        
        # Track
        self.registry.register(TrackListCommand())
        self.registry.register(TrackAddCommand())
        self.registry.register(TrackSelectCommand())
        self.registry.register(TrackDeleteCommand())
        
        # Segment
        self.registry.register(SegmentListCommand())
        self.registry.register(SegmentSelectCommand())
        self.registry.register(SegmentNormalizeCommand())
        self.registry.register(SegmentAddPointCommand())
        self.registry.register(SegmentDeletePointCommand())
        self.registry.register(SegmentDeleteCommand())
        self.registry.register(SegmentUpdatePointCommand())
        self.registry.register(SegmentCreateCommand())
        
        # Channel & Filter
        self.registry.register(ChannelSelectCommand())
        self.registry.register(FilterSetCommand())
        
        # Preset
        self.registry.register(PresetListCommand())
        self.registry.register(PresetLoadCommand())
        self.registry.register(PresetApplyCommand())
        
        # Envelope
        self.registry.register(EnvelopeListCommand())
        self.registry.register(EnvelopeSelectCommand())
        
        # UI State
        self.registry.register(ShowImplicitSetCommand())
    
    def execute(self, command_line: str) -> CommandResult:
        """
        Execute a command
        
        Args:
            command_line: "command arg1 arg2 ..."
        
        Returns:
            CommandResult
        """
        command_line = command_line.strip()
        
        # Skip empty lines and comments
        if not command_line or command_line.startswith('#'):
            return CommandResult(True, "")
        
        # Parse command line
        parts = command_line.split()
        cmd_name = parts[0]
        args = parts[1:] if len(parts) > 1 else []
        
        # Get command
        command = self.registry.get(cmd_name)
        if not command:
            return CommandResult(False, f"Unknown command: {cmd_name}")
        
        # Validate
        error = command.validate(args)
        if error:
            return CommandResult(False, error)
        
        # Execute
        try:
            result = command.execute(args, self.context)
            
            # Add to history if successful
            if result.success:
                self.history.append(command_line)
            
            return result
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            return CommandResult(False, f"Command failed: {e}")
    
    def execute_script(self, script: str) -> List[CommandResult]:
        """
        Execute multiple commands from script
        
        Args:
            script: Multi-line string with commands
        
        Returns:
            List of CommandResults
        """
        results = []
        
        for line_no, line in enumerate(script.splitlines(), 1):
            line = line.strip()
            
            # Skip empty and comments
            if not line or line.startswith('#'):
                continue
            
            result = self.execute(line)
            results.append(result)
            
            # Output to GUI/console
            self.context.output(f"{line_no:3d}> {line}")
            self.context.output(f"     {result}")
            if stop_on_error and not result.success:
                break        
        return results
    
    def set_output_callback(self, callback: Callable[[str], None]):
        """Set output callback for GUI integration"""
        self.context.output_callback = callback
    
    def get_state(self):
        """Get UI state (for GUI queries)"""
        return self.context.ui_state
