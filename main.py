# main_cli_v3.py
"""
TrackViz - Pure CLI-Driven Architecture

MINDEN művelet CLI parancs.
GUI/Script → CLI Engine → Execute

Architecture:
    CLI Engine (központ)
        ↑
        ├── GUI → Controller → CLI parancsok
        ├── Script → CLI parancsok
        └── Direct CLI → parancsok
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

#from trackviz.app.persistence.sql_db import Database
#from trackviz.app.persistence.sql_db import SQLiteDB
#from trackviz.core.track_query_sql import TrackQueryService
#from trackviz.app.services.bind_service import BindService
#from trackviz.database.segment_preset_loader import SegmentPresetDBLoader
from trackviz.gui.gui_patch_for_cli import patch_controller
# NEW: CLI Engine v3
from trackviz.core.cli.cli_engine_v3 import CLIEngine

# NEW: Controller v3 (pure CLI proxy)
from trackviz.gui.controller_cli import ControllerCLI

# GUI (unchanged)
from trackviz.gui.trackviz_gui import TrackVizGUI


def main():
    print("=" * 70)
    print("TrackViz - Pure CLI-Driven Architecture v3")
    print("=" * 70)
    
    # ========================================
    # DATABASE SETUP
    # ========================================
    print("\n[1/5] Setting up database...")
    
    #db = Database()
    #sql_db = SQLiteDB("trackviz.db")
    
    with open("database/schema.sql", "r", encoding="utf-8") as f:
        sql_db.executescript(f.read())
    
    print("  ✓ Database ready")
    
    # ========================================
    # SERVICES
    # ========================================
    print("[2/5] Initializing services...")
    
    #track_query = TrackQueryService(sql_db)
    #bind_service = BindService(sql_db)
    #preset_loader = SegmentPresetDBLoader(sql_db, "gui/segment_presets.json")
    
    print("  ✓ Services ready")
    
    # ========================================
    # CLI ENGINE (CENTRAL)
    # ========================================
    print("[3/5] Starting CLI Engine...")
    
    cli_engine = CLIEngine(
        sql_db=sql_db,
        bind_service=bind_service,
        preset_loader=preset_loader,
        ui_state=db.ui_state
    )
				
    num_commands = len(cli_engine.registry.list_commands())
    print(f"  ✓ CLI Engine ready")
    print(f"  ✓ {num_commands} commands registered")
    
    # ========================================
    # CONTROLLER (CLI PROXY)
    # ========================================
    print("[4/5] Creating Controller...")
    
    controller = ControllerCLI(
        database=db,
        sql_db=sql_db,
        track_query=track_query
    )
    
    # Inject CLI into controller
    controller.set_cli(cli_engine)
    controller = patch_controller(controller)
    print("  ✓ Controller ready (pure CLI proxy)")
    
    # ========================================
    # GUI
    # ========================================
    print("[5/5] Starting GUI...")
    
    app = TrackVizGUI(
        database=db,
        controller=controller
    )
    
    print("\n" + "=" * 70)
    print("✓ All systems ready")
    print("=" * 70)
    
    print("\nArchitecture:")
    print("  GUI → Controller → CLI Engine → Commands → DB")
    print("             (proxy)      (central)")
    
    print("\nAvailable commands:")
    for i, cmd_name in enumerate(sorted(cli_engine.registry.list_commands())[:8], 1):
        cmd = cli_engine.registry.get(cmd_name)
        print(f"  {i}. {cmd_name:<20} {cmd.help_text}")
    
    remaining = num_commands - 8
    if remaining > 0:
        print(f"  ... and {remaining} more (type 'help' in CLI)")
    
    print("\nCLI Console: All commands are logged")
    print("Type commands directly in the CLI console")
    
    # ========================================
    # START APPLICATION
    # ========================================
    print("\nStarting GUI application...")
    print("-" * 70)
    
    try:
        app.mainloop()
    except KeyboardInterrupt:
        print("\n\nShutdown requested...")
    except Exception as e:
        print(f"\n\nFatal error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        print("\nCleaning up...")
        print("Goodbye!")


def run_cli_only():
    """
    CLI-only mode (no GUI)
    
    Usage:
        python main_cli_v3.py --cli
    """
    print("=" * 70)
    print("TrackViz - CLI Mode")
    print("=" * 70)
    
    # Setup
    db = Database()
    sql_db = SQLiteDB("trackviz.db")
    
    with open("database/schema.sql", "r", encoding="utf-8") as f:
        sql_db.executescript(f.read())
    
    track_query = TrackQueryService(sql_db)
    bind_service = BindService(sql_db)
    preset_loader = SegmentPresetDBLoader(sql_db, "gui/segment_presets.json")
    
    cli_engine = CLIEngine(
        sql_db=sql_db,
        bind_service=bind_service,
        preset_loader=preset_loader,
        ui_state=db.ui_state
    )
    
    print(f"\n{len(cli_engine.registry.list_commands())} commands available")
    print("Type 'help' for command list, 'exit' to quit\n")
    
    # Interactive CLI loop
    while True:
        try:
            line = input("trackviz> ").strip()
            
            if not line:
                continue
            
            if line in ('exit', 'quit', 'q'):
                break
            
            result = cli_engine.execute(line)
            print(result)
            
            if result.data:
                print(f"Data: {result.data}")
        
        except KeyboardInterrupt:
            print("\nUse 'exit' to quit")
        except EOFError:
            break
        except Exception as e:
            print(f"Error: {e}")
    
    print("\nGoodbye!")


def run_script(script_path: str):
    """
    Run a script file
    
    Usage:
        python main_cli_v3.py --script example.txt
    """
    print(f"Running script: {script_path}")
    
    # Setup
    db = Database()
    sql_db = SQLiteDB("trackviz.db")
    
    with open("database/schema.sql", "r", encoding="utf-8") as f:
        sql_db.executescript(f.read())
    
    track_query = TrackQueryService(sql_db)
    bind_service = BindService(sql_db)
    preset_loader = SegmentPresetDBLoader(sql_db, "gui/segment_presets.json")
    
    cli_engine = CLIEngine(
        sql_db=sql_db,
        bind_service=bind_service,
        preset_loader=preset_loader,
        ui_state=db.ui_state
    )
    
    # Read and execute script
    with open(script_path, 'r', encoding='utf-8') as f:
        script = f.read()
    
    results = cli_engine.execute_script(script)
    
    # Summary
    success = sum(1 for r in results if r.success)
    total = len(results)
    
    print(f"\n{'=' * 70}")
    print(f"Script completed: {success}/{total} commands succeeded")
    print(f"{'=' * 70}")
    
    if success < total:
        sys.exit(1)


if __name__ == "__main__":
    # Parse command line
    if len(sys.argv) > 1:
        if sys.argv[1] == "--cli":
            run_cli_only()
        elif sys.argv[1] == "--script" and len(sys.argv) > 2:
            run_script(sys.argv[2])
        else:
            print("Usage:")
            print("  python main_cli_v3.py              # GUI mode (default)")
            print("  python main_cli_v3.py --cli        # CLI-only mode")
            print("  python main_cli_v3.py --script <file>  # Run script")
            sys.exit(1)
    else:
        main()
