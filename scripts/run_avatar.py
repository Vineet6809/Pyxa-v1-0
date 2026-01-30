"""
PyXA Avatar Launcher

Launches the Godot 4 Avatar Sidecar for PyXA.

Usage:
    1. Development: Runs the Godot project directly using godot.exe
    2. Production: Runs the exported PyXA_Avatar.exe
"""
import os
import subprocess
import shutil

# Common Godot installation paths on Windows
GODOT_PATHS = [
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src", "pyxa", "avatar", "Godot_v4.6-stable_win64.exe", "Godot_v4.6-stable_win64.exe")), # Local copy (Nested)
    r"D:\Download-edge\Godot_v4.6-stable_win64.exe",
    r"C:\Program Files\Godot\Godot_v4.2-stable_win64.exe",
    r"C:\Program Files (x86)\Godot\Godot_v4.2-stable_win64.exe",
    r"C:\Godot\Godot_v4.2.1-stable_win64.exe",
    r"C:\Godot\godot.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Godot\godot.exe"),
]

def find_godot_executable() -> str | None:
    """Finds Godot executable on the system."""
    # Check if 'godot' is in PATH
    godot_in_path = shutil.which("godot")
    if godot_in_path:
        return godot_in_path
    
    # Check common installation paths
    for path in GODOT_PATHS:
        expanded = os.path.expandvars(path)
        if os.path.exists(expanded):
            return expanded
    
    return None

def launch_avatar():
    """
    Launches the Godot Avatar Sidecar process.
    
    Tries exported executable first, falls back to running Godot project.
    """
    base_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.normpath(os.path.join(base_dir, ".."))
    
    # Path to exported executable
    avatar_exe = os.path.join(project_root, "src", "pyxa", "assets", "avatar", "PyXA_Avatar.exe")
    
    # Path to Godot project
    godot_project = os.path.join(project_root, "godot", "project.godot")
    
    # Try exported executable first (Production)
    if os.path.exists(avatar_exe):
        print(f"[LAUNCHER] Launching exported Avatar: {avatar_exe}")
        try:
            subprocess.Popen([avatar_exe], cwd=os.path.dirname(avatar_exe))
            print("[LAUNCHER] Avatar launched successfully.")
            return
        except Exception as e:
            print(f"[LAUNCHER] Failed to launch exported avatar: {e}")
    
    # Fall back to Godot project (Development)
    if os.path.exists(godot_project):
        godot_exe = find_godot_executable()
        if godot_exe:
            print(f"[LAUNCHER] Running Godot project: {godot_project}")
            print(f"[LAUNCHER] Using Godot: {godot_exe}")
            try:
                subprocess.Popen([godot_exe, "--path", os.path.dirname(godot_project)])
                print("[LAUNCHER] Godot project launched successfully.")
                return
            except Exception as e:
                print(f"[LAUNCHER] Failed to run Godot: {e}")
        else:
            print("[LAUNCHER] Godot executable not found.")
            print("[LAUNCHER] Please install Godot 4.x and add it to PATH, or set GODOT_PATH environment variable.")
    else:
        print(f"[LAUNCHER] Godot project not found at: {godot_project}")
    
    print("[LAUNCHER] Avatar launch failed. See README_PHASE5.md for setup instructions.")

if __name__ == "__main__":
    launch_avatar()
