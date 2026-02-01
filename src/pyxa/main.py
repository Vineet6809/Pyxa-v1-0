"""
PyXA - Python Extensible Agent
A Local-First Digital Operator for Windows 11

This is the main entry point for the PyXA application.
Theme: "Solid Modern Obsidian" (User rejected Glassmorphism)
"""

import sys
import os
import subprocess
import shutil
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt

from pyxa.ui.main_window import PyXAMainWindow


def _find_godot_executable() -> str | None:
    """Finds Godot executable on the system."""
    # Check local bundled Godot first
    base_dir = os.path.dirname(os.path.abspath(__file__))
    
    GODOT_PATHS = [
        os.path.join(base_dir, "avatar", "Godot_v4.6-stable_win64.exe", "Godot_v4.6-stable_win64.exe"),
        r"D:\Download-edge\Godot_v4.6-stable_win64.exe",
        r"C:\Program Files\Godot\Godot_v4.2-stable_win64.exe",
        r"C:\Godot\godot.exe",
    ]
    
    for path in GODOT_PATHS:
        if os.path.exists(path):
            return path
    
    # Check PATH
    return shutil.which("godot")


def _launch_avatar():
    """Launches the Godot Avatar Sidecar process."""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Path to Godot project
    godot_project_dir = os.path.normpath(os.path.join(base_dir, "..", "..", "godot"))
    project_godot = os.path.join(godot_project_dir, "project.godot")
    
    # Check for exported executable first
    avatar_exe = os.path.join(base_dir, "assets", "avatar", "PyXA_Avatar.exe")
    
    if os.path.exists(avatar_exe):
        print(f"[AVATAR] Launching exported avatar: {avatar_exe}")
        try:
            subprocess.Popen([avatar_exe], cwd=os.path.dirname(avatar_exe))
            return True
        except Exception as e:
            print(f"[AVATAR] Failed: {e}")
    
    # Fall back to Godot project
    if os.path.exists(project_godot):
        godot_exe = _find_godot_executable()
        if godot_exe:
            print(f"[AVATAR] Launching Godot project: {godot_project_dir}")
            print(f"[AVATAR] Using Godot: {godot_exe}")
            try:
                subprocess.Popen([godot_exe, "--path", godot_project_dir], cwd=godot_project_dir)
                return True
            except Exception as e:
                print(f"[AVATAR] Godot launch failed: {e}")
        else:
            print("[AVATAR] Godot executable not found on system.")
    else:
        print(f"[AVATAR] project.godot not found at: {project_godot}")
    
    print("[AVATAR] ⚠️ Avatar disabled. See README_PHASE5.md for setup.")
    return False


def main() -> None:
    """Initialize and run the PyXA application."""
    # Enable High DPI scaling for crisp UI on high-res displays
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    
    app = QApplication(sys.argv)
    
    # 1. Initialize Agent Loop (The Brain)
    from pyxa.core.agent_loop import AgentLoop
    from pyxa.server.api import app as fastapi_app, app_state
    
    agent = AgentLoop()
    app_state["agent"] = agent
    app_state["qapp"] = app # Register GUI app instance
    
    # Connect Agent Signals
    agent.ui_log_signal.connect(lambda author, msg: print(f"[{author}] {msg}"))
    agent.error_occurred.connect(lambda err: print(f"[ERROR] {err}"))
    
    agent.start() # Start QThread
    
    # 2. Start Backend API (The Ears/Mouth)
    import uvicorn
    import threading
    
    def run_server():
        print("[PyXA] Starting API Server on port 8000...")
        config = uvicorn.Config(fastapi_app, host="0.0.0.0", port=8000, log_level="info")
        server = uvicorn.Server(config)
        # Critical: Disable signal handlers in background thread
        # because signal.signal only works in Main Thread
        # Use simple run() but avoid overwriting signals
        # Actually server.run() calls install_signals unless we tell it not to?
        # server.run() calls self.install_signal_handlers()
        # There is no config option to disable it directly in Config init?
        # Actually standard practice:
        # Override install_signal_handlers to do nothing or call run in specific way?
        # Wait, uvicorn.run has no signal param?
        # Config has? No.
        # But we can override the method on the instance.
        server.install_signal_handlers = lambda: None
        server.run()
        
    server_thread = threading.Thread(target=run_server, daemon=True)
    server_thread.start()
    
    # 3. Launch Avatar Sidecar (Godot)
    _launch_avatar()
    
    # 4. Create and show the main window (sidecar panel)
    window = PyXAMainWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
