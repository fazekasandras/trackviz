# step_fix_command_imports.py
from pathlib import Path

root = Path("trackviz/app/cli/commands")

for py in root.glob("*.py"):
    text = py.read_text(encoding="utf-8")
    if "cli.base import Command" in text:
        text = text.replace(
            "from trackviz.app.cli.engine import Command",
            "from trackviz.app.cli.engine import Command"
        )
        py.write_text(text, encoding="utf-8")
        print("FIXED:", py)
