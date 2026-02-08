from typing import Any

class CommandResult:
    """Parancs eredmény egységes formátumban"""
    def __init__(self, success: bool, message: str = "", data: Any = None):
        self.success = success
        self.message = message
        self.data = data

    def __str__(self):
        if self.success:
            return f"✓ {self.message}" if self.message else "✓ OK"
        return f"✗ {self.message}" if self.message else "✗ ERROR"


