# AUTO-GENERATED FROM _legacy_all.py
# STEP 2 – command split

from typing import List, Optional
from trackviz.app.cli.engine import Command, CLIContext, CommandResult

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
