"""
PyXA Launch Script (Orchestrator)

Launches:
1. Godot Sidecar (Avatar) - if available
2. PyXA Agent (Main Process)
"""

import subprocess
import time
import os
import sys
from pathlib import Path

def main():
    print("════════════════════════════════════════════")
    print("   PyXA Digital Operator - Launch System")
    print("════════════════════════════════════════════")
    
    root_dir = Path(__file__).parent.absolute()
    godot_path = root_dir / "godot"
    godot_exe = None
    
    # 1. Attempt to launch Godot Sidecar
    # Check for exported exe first
    if (root_dir / "Avatar.exe").exists():
        godot_exe = root_dir / "Avatar.exe"
        print("[LAUNCH] Found Avatar Export: Avatar.exe")
    else:
        # Check for Godot executable in PATH or standard locations?
        # For development, we might not launch it automatically if not exported.
        print("[LAUNCH] No Avatar.exe found. Running in Headless/Dev mode (or open Godot manually).")

    godot_process = None
    if godot_exe:
        print("[LAUNCH] Starting Avatar Sidecar...")
        try:
            godot_process = subprocess.Popen([str(godot_exe)])
            time.sleep(2) # Wait for it to init
        except Exception as e:
            print(f"[ERROR] Failed to launch Godot: {e}")

    # 2. Launch Main Agent
    print("[LAUNCH] Starting PyXA Core...")
    try:
        # We run the main run.py
        run_script = root_dir / "run.py"
        subprocess.run([sys.executable, str(run_script)])
    except KeyboardInterrupt:
        print("\n[LAUNCH] Stopping...")
    finally:
        # Cleanup
        if godot_process:
            print("[LAUNCH] Terminating Avatar...")
            godot_process.terminate()

if __name__ == "__main__":
    main()
