"""
PyXA Orchestrator - Phase 9 Complete
Runs the entire Distributed System:
1. Brain: FastAPI Server (Uvicorn)
2. Body: Godot Sidecar (Avatar)
3. Face: Tauri Frontend (Mission Control)
"""

import os
import sys
import time
import subprocess
import threading
import signal
from pathlib import Path

# Paths
ROOT_DIR = Path(__file__).parent
GODOT_BIN = "C:/Program Files/Godot/Godot_v4.2.1-stable_win64.exe" # Adjust if needed or use from config
GODOT_PROJECT = ROOT_DIR / "godot_project/project.godot" # Verify path
TAURI_DIR = ROOT_DIR / "ui/dashboard"

# Process Handlers
processes = []
backend_process = None
godot_process = None

def run_backend():
    print("[ORCHESTRATOR] Starting Brain (FastAPI)...")
    # Using python -m uvicorn ... to ensure same python env
    cmd = [sys.executable, "-m", "uvicorn", "src.pyxa.server.api:app", "--port", "8000", "--host", "127.0.0.1"]
    global backend_process
    backend_process = subprocess.Popen(cmd)
    processes.append(backend_process)
    backend_process.wait()

def run_godot():
    # Attempt to find Godot
    # If not in standardized path, check env or skip
    # For now, we assume standard install or just print warning
    godot_exe = "godot" # Hope it's in PATH
    
    # Try specific path provided by user
    user_path = ROOT_DIR / "godot/Godot_v4.6-stable_win64.exe/Godot_v4.6-stable_win64.exe"
    
    # Common paths
    common_paths = [
        str(user_path),
        r"C:\Program Files\Godot\Godot_v4.3-stable_win64.exe",
        r"C:\Program Files\Godot\Godot_v4.2.1-stable_win64.exe"
    ]
    
    found_exe = shutil.which("godot")
    if not found_exe:
        for path in common_paths:
            if os.path.exists(path):
                found_exe = path
                break
    
    if not found_exe:
        print("[ORCHESTRATOR] ⚠️ Godot executable not found. Avatar will be offline.")
        return

    print(f"[ORCHESTRATOR] Starting Body (Godot) from {found_exe}...")
    # Launch project
    # Project path: d:\new-AI\Pyxa\Pyxa-v1\project.godot ? check dirs
    # Based on previous context, root has godot files or there's a godot dir.
    # Previous task mentioned: "Materialize Godot Project (project.godot)"
    
    # Let's find project.godot
    project_path = ROOT_DIR / "godot/project.godot"
    launch_path = ROOT_DIR / "godot"
    
    if project_path.exists():
        cmd = [found_exe, "--path", str(launch_path)]
    else:
        print("[ORCHESTRATOR] ⚠️ project.godot not found in godot/ subdir.")
        # Fallback to root
        if (ROOT_DIR / "project.godot").exists():
            cmd = [found_exe, "--path", str(ROOT_DIR)]
        else:
            return

    global godot_process
    godot_process = subprocess.Popen(cmd, creationflags=subprocess.DETACHED_PROCESS)
    processes.append(godot_process)
    # Don't wait, it runs independent

def run_frontend():
    print("[ORCHESTRATOR] Starting Face (Tauri/Vite)...")
    if not (TAURI_DIR / "package.json").exists():
        print("[ORCHESTRATOR] ❌ Dashboard not found in ui/dashboard")
        return

    # Use npm run tauri dev to launch the actual window
    # "npm run dev" only starts the server
    cmd = ["npm", "run", "tauri", "dev"]
    # use shell=True on windows for npm
    print("[ORCHESTRATOR] Launching Tauri Window...")
    p = subprocess.Popen(cmd, cwd=str(TAURI_DIR), shell=True)
    processes.append(p)
    # Vite runs indefinitely
    # p.wait() # Don't wait here due to threading usage in main


import shutil # Late import

def input_loop():
    print("[ORCHESTRATOR] Type 'q' to quit all.")
    while True:
        i = input()
        if i.lower() == 'q':
            print("Shutting down...")
            for p in processes:
                p.kill() # or terminate
            os._exit(0)


# 4. Start Watchdog (Self-Healing)
import psutil
from src.pyxa.core.watchdog import SystemMonitor

def get_godot_pid():
    global godot_process
    if godot_process and godot_process.poll() is None:
        return godot_process.pid
    return None

def restart_backend_wrapper():
    global backend_process
    print("[ORCHESTRATOR] Watchdog requested Backend restart...")
    if backend_process:
        backend_process.kill()
        processes.remove(backend_process)
    
    # Run in thread to not block watchdog
    t = threading.Thread(target=run_backend, daemon=True)
    t.start()

def restart_godot_wrapper():
    global godot_process
    print("[ORCHESTRATOR] Watchdog requested Avatar restart...")
    if godot_process:
        if godot_process.poll() is None:
            godot_process.kill()
        if godot_process in processes:
            processes.remove(godot_process)
    
    run_godot()

if __name__ == "__main__":
    # 1. Start Backend in Thread
    t_backend = threading.Thread(target=run_backend, daemon=True)
    t_backend.start()
    
    # Wait for backend to warm up
    time.sleep(2)
    
    # 2. Start Frontend (Face)
    t_frontend = threading.Thread(target=run_frontend, daemon=True)
    t_frontend.start()
    
    # Wait for Frontend to initialize (Visual Wait)
    print("[ORCHESTRATOR] Waiting for App Window (PyXA)...")
    import uiautomation as auto
    
    # Poll for window existence (Max 30s)
    app_ready = False
    for _ in range(60): # 30 seconds
        try:
            # Check for PyXA or Mission Control
            win = auto.WindowControl(searchDepth=1, Name="PyXA")
            if not win.Exists(0, 0):
                 win = auto.WindowControl(searchDepth=1, Name="PyXA Mission Control")
                 
            if win.Exists(0, 0):
                print("[ORCHESTRATOR] App Window detected!")
                app_ready = True
                break
        except:
            pass
        time.sleep(0.5)
        
    if not app_ready:
        print("[ORCHESTRATOR] ⚠️ App Window not detected in 30s. Launching Avatar anyway.")
    
    # 3. Start Godot (Body) [DISABLED BY USER REQUEST]
    # run_godot()
    
    # 4. Start Watchdog
    monitor = SystemMonitor(
        restart_backend_callback=restart_backend_wrapper,
        restart_godot_callback=restart_godot_wrapper,
        godot_pid_provider=get_godot_pid
    )
    monitor.start()
    
    try:
        input_loop()
    except KeyboardInterrupt:
        print("\n[ORCHESTRATOR] Interrupted.")
        monitor.stop()
        for p in processes:
            p.terminate()
