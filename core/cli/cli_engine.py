# core/cli/cli_engine.py

from typing import List, Optional
from trackviz.app.services.bind_service import BindService
from trackviz.database.segment_preset_loader import SegmentPresetDBLoader

class CLIEngine:
    def __init__(self, *, sql_db, bind_service, preset_loader, ui_state):
        self.sql_db = sql_db
        self.bind = bind_service
        self.presets = preset_loader
        self.ui = ui_state

        self.commands = {
            "help": self.cmd_help,
            "state.show": self.cmd_state_show,
            "segments": self.cmd_segments,
        }
        self._register_commands()
        
    def _cmd(self, name, fn, *, help=""):
        self.commands[name] = {
            "fn": fn,
            "help": help
        }
        
    def _register_commands(self):
        self._cmd(
            "help",
            self.cmd_help,
            help="List available commands or help <command>"
        )
        self._cmd(
            "state.show",
            self.cmd_state_show,
            help="Show current active UI/CLI state"
        )
        self._cmd(
            "segment.list",
            self.cmd_segment_list,
            help="List all segments"
        )
        self._cmd(
            "segment.select",
            self.cmd_segment_select,
            help="Select segment by id or name"
        )
        self._cmd(
            "segment.normalize",
            self.cmd_segment_normalize,
            help="Recalculate time_norm for active segment"
        )

    # ---------------- core ----------------
    def execute(self, command):
        """
        CLI belépési pont.
        command: str
        return: str (GUI / script számára)
        """

        # --- 0. engine sanity ---
        if not hasattr(self, "commands"):
            return "⚠️ CLI engine nem inicializált"

        # --- 1. input normalizálás ---
        if command is None:
            return "[ERROR] empty command"

        raw = str(command)
        cmdline = raw.strip()

        if not cmdline:
            return "[ERROR] empty command"

        # --- 2. tokenizálás ---
        parts = cmdline.split()
        cmd_name = parts[0]
        args = parts[1:]

        # --- 3. parancs keresés ---
        handler = self.commands.get(cmd_name)
        if handler is None:
            return f"[ERROR] unknown command: {cmd_name}"

        # --- 4. végrehajtás ---
        try:
            result = handler(args)
        except Exception as e:
            return f"[EXCEPTION] {type(e).__name__}: {e}"

        # --- 5. eredmény normalizálás ---
        if result is None:
            return ""

        if isinstance(result, (list, tuple)):
            return "\n".join(str(x) for x in result)

        return str(result)

    def run_batch(self, text: str) -> list[str]:
        output = []

        for lineno, line in enumerate(text.splitlines(), start=1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue

            output.append(f"> {line}")
            res = self.execute(line)
            if res:
                output.append(res)

        return output

    # ================= COMMANDS =================
    def cmd_help(self, *args):
        if not args:
            out = ["Available commands:"]
            for name, meta in sorted(self.commands.items()):
                out.append(f"  {name:<20} {meta['help']}")
            return "\n".join(out)

        cmd = args[0]
        meta = self.commands.get(cmd)
        if not meta:
            return f"[ERROR] Unknown command: {cmd}"

        return f"{cmd} – {meta['help']}"
        
    def cmd_state_show(self, args):
        return [
            f"track_id = {getattr(self.ui_state, 'track_id', None)}",
            f"segment_id = {getattr(self.ui_state, 'active_segment_id', None)}",
            f"show_implicit = {getattr(self.ui_state, 'show_implicit', False)}",
        ]


    def cmd_segment_list(self):
        rows = self.sql_db.query(
            "SELECT segment_id, segment_name, segment_source FROM segment"
        )

        if not rows:
            return "No segments."

        out = ["Segments:"]
        for r in rows:
            mark = "*" if self.ui.active_segment_id == r["segment_id"] else " "
            out.append(
                f"{mark} [{r['segment_id']}] {r['segment_name']} ({r['segment_source']})"
            )
        return "\n".join(out)
        
    def cmd_segment_select(self, key=None):
        if not key:
            return "[ERROR] segment.select <id|name>"

        if key.isdigit():
            row = self.sql_db.query_one(
                "SELECT segment_id FROM segment WHERE segment_id=?",
                (int(key),)
            )
        else:
            row = self.sql_db.query_one(
                "SELECT segment_id FROM segment WHERE segment_name=?",
                (key,)
            )

        if not row:
            return "[ERROR] Segment not found"

        self.ui.active_segment_id = row["segment_id"]
        return f"Active segment set to {row['segment_id']}"
        
    def cmd_segment_normalize(self):
        sid = self.ui.active_segment_id
        if not sid:
            return "[ERROR] No active segment"

        self.bind.recalc_segment(sid)
        return f"Segment {sid} normalized (time_norm)"

    def cmd_recalc(self, args: List[str]) -> str:
        if not args:
            return "Usage: recalc <segment_id>"

        try:
            segment_id = int(args[0])
        except ValueError:
            return "segment_id must be an integer"

        self.bind.recalc_segment(segment_id)
        return f"Segment {segment_id} recalculated."

    def cmd_load_presets(self, args: List[str]) -> str:
        if self.preset_loader is None:
            return "No preset loader configured."
        self.preset_loader.load()
        return "Segment presets loaded."
