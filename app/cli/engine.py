from trackviz.app.core.result import CommandResult
from trackviz.app.core.state import StateChangeEvent, AppState
from trackviz.app.core.context import CLIContext

# cli_engine_v2.py
"""
CLI Engine v2 - Command-driven architecture

Központi parancsértelmező és végrehajtó motor.
Minden műveletet parancsok hajtanak végre (GUI, Script, CLI).
Observer pattern alapú state management.
"""

from typing import Dict, List, Callable, Any, Optional
from dataclasses import dataclass, field
from enum import Enum


class Command:
    """Base command class"""
    def __init__(self, name: str, description: str = ""):
        self.name = name
        self.description = description
    
    def execute(self, args: List[str], context: 'CLIContext') -> CommandResult:
        """Execute command - override in subclass"""
        raise NotImplementedError
    
    def validate(self, args: List[str]) -> Optional[str]:
        """Validate arguments - return error message or None"""
        return None
    
    def get_help(self) -> str:
        """Get command help text"""
        return f"{self.name} - {self.description}"


class CommandRegistry:
    """Command registry and dispatcher"""
    def __init__(self):
        self.commands: Dict[str, Command] = {}
        self.aliases: Dict[str, str] = {}
    
    def register(self, command: Command, aliases: List[str] = None):
        """Register a command"""
        self.commands[command.name] = command
        if aliases:
            for alias in aliases:
                self.aliases[alias] = command.name
    
    def get(self, name: str) -> Optional[Command]:
        """Get command by name or alias"""
        # Check aliases first
        if name in self.aliases:
            name = self.aliases[name]
        return self.commands.get(name)
    
    def list_commands(self) -> List[str]:
        """Get all command names"""
        return sorted(self.commands.keys())
        
    def auto_discover(self):
        import pkgutil
        import importlib
        from trackviz.app.cli import commands

        for _, module_name, _ in pkgutil.iter_modules(commands.__path__):
            importlib.import_module(f"{commands.__name__}.{module_name}")

class CLIEngine:
    """
    Central CLI Engine
    
    All operations go through commands:
    - GUI sends commands
    - Scripts send commands
    - Direct CLI sends commands
    
    State changes trigger observer notifications.
    """
    
    def __init__(self, sql_db, bind_service, track_query, preset_loader):
        self.state = AppState()
        self.registry = CommandRegistry()
        self.registry.auto_discover()

        self.context = CLIContext(
            state=self.state,
            sql_db=sql_db,
            bind_service=bind_service,
            track_query=track_query,
            preset_loader=preset_loader
        )
        
        # Register built-in commands
        self._register_builtin_commands()
        
        # Command history
        self.history: List[str] = []
    
    def _register_builtin_commands(self):
        """Register all built-in commands"""
        from trackviz.app.cli.commands._legacy_all import (
            HelpCommand,
            StateShowCommand,
            TrackListCommand,
            TrackLoadCommand,
            SegmentListCommand,
            SegmentSelectCommand,
            SegmentNormalizeCommand,
            ChannelSelectCommand,
            FilterSetCommand,
        )
        
        self.registry.register(HelpCommand(self.registry))
        self.registry.register(StateShowCommand())
        self.registry.register(TrackListCommand(), aliases=['tracks'])
        self.registry.register(TrackLoadCommand())
        self.registry.register(SegmentListCommand(), aliases=['segments'])
        self.registry.register(SegmentSelectCommand(), aliases=['seg'])
        self.registry.register(SegmentNormalizeCommand())
        self.registry.register(ChannelSelectCommand(), aliases=['ch'])
        self.registry.register(FilterSetCommand())
    
    def execute(self, command_line: str) -> CommandResult:
        """
        Execute a command line
        
        Format: command_name [arg1] [arg2] ...
        
        Returns: CommandResult
        """
        command_line = command_line.strip()
        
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
            return CommandResult(False, f"Command failed: {e}")
    
    def execute_script(self, script: str) -> List[CommandResult]:
        """
        Execute a script (multiple commands)
        
        Returns list of results for each command
        """
        results = []
        
        for line_no, line in enumerate(script.splitlines(), 1):
            line = line.strip()
            
            # Skip empty lines and comments
            if not line or line.startswith('#'):
                continue
            
            result = self.execute(line)
            results.append(result)
            
            # Output
            self.context.output(f"{line_no:3d}> {line}")
            self.context.output(f"     {result}")
            
            # Stop on error if needed
            # (could be configurable)
        
        return results
    
    def set_output_callback(self, callback: Callable[[str], None]):
        """Set callback for output messages (for GUI integration)"""
        self.context.output_callback = callback
    
    def subscribe(self, event: StateChangeEvent, callback: Callable):
        """Subscribe to state changes"""
        self.state.subscribe(event, callback)
    
    def get_state(self) -> AppState:
        """Get current state (read-only access)"""
        return self.state
