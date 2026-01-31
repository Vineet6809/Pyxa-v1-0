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
    
    # Launch Avatar Sidecar (Godot)
    _launch_avatar()
    
    # Create and show the main window (sidecar panel)
    window = PyXAMainWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
