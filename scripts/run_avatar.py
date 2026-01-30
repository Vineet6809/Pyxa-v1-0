import os
import subprocess
import sys

def launch_avatar():
    """
    Launches the Godot Avatar Sidecar process.
    """
    # Placeholder path - User needs to export Godot project here
    base_dir = os.path.dirname(os.path.abspath(__file__))
    avatar_path = os.path.join(base_dir, "..", "src", "pyxa", "assets", "avatar", "PyXA_Avatar.exe")
    avatar_path = os.path.normpath(avatar_path)
    
    if not os.path.exists(avatar_path):
        print(f"[LAUNCHER] Avatar executable not found at: {avatar_path}")
        print("[LAUNCHER] Please export the Godot project to this location.")
        return

    print(f"[LAUNCHER] Launching Avatar Sidecar: {avatar_path}")
    try:
        # Popen to run non-blocking
        subprocess.Popen([avatar_path], cwd=os.path.dirname(avatar_path))
        print("[LAUNCHER] Avatar launched successfully.")
    except Exception as e:
        print(f"[LAUNCHER] Failed to launch avatar: {e}")

if __name__ == "__main__":
    launch_avatar()
