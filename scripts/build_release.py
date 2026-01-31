"""
PyXA Master Build Script.

Automates the production build process:
1. Frontend: Builds Tauri/Vite dashboard.
2. Backend: Bundles Python environment via PyInstaller.
3. Distribution: Organizes everything into `dist/PyXA_Release`.

Usage: python scripts/build_release.py
"""

import os
import sys
import shutil
import subprocess
import PyInstaller.__main__
from pathlib import Path

# Paths
ROOT_DIR = Path(__file__).parent.parent
UI_DIR = ROOT_DIR / "ui" / "dashboard"
DIST_DIR = ROOT_DIR / "dist" / "PyXA_Release"
ICON_PATH = ROOT_DIR / "assets" / "icon.ico" # Assuming an icon exists, or we skip

def clean_dist():
    """Clean previous builds."""
    print(f"[BUILD] Cleaning {DIST_DIR}...")
    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True, exist_ok=True)

def build_frontend():
    """Build the Tauri/Vite frontend."""
    print("[BUILD] Building Frontend (npm run build)...")
    
    if not UI_DIR.exists():
        print(f"[BUILD] ⚠️ UI Directory not found at {UI_DIR}. Skipping Frontend build.")
        return

    # Install deps if needed (optional, assuming dev setup)
    # subprocess.run(["npm", "install"], cwd=UI_DIR, shell=True, check=True)
    
    try:
        subprocess.run(["npm", "run", "build"], cwd=UI_DIR, shell=True, check=True)
    except subprocess.CalledProcessError as e:
        print(f"[BUILD] ❌ Frontend build failed: {e}")
        sys.exit(1)

def build_backend():
    """Build the Python backend using PyInstaller."""
    print("[BUILD] Building Backend (PyInstaller)...")
    
    # Entry point is run_all.py (Orchestrator) because it launches everything
    entry_point = str(ROOT_DIR / "run_all.py")
    
    # Hidden imports required for dynamic loading/reflection
    hidden_imports = [
        "--hidden-import=winrt",
        "--hidden-import=winsdk",
        "--hidden-import=realtime_stt",
        "--hidden-import=cryptography", 
        "--hidden-import=fastapi",
        "--hidden-import=uvicorn",
        "--hidden-import=engineio.async_drivers.asgi", # Often needed for uvicorn
        "--hidden-import=pyxa.server.api", # Ensure API is bundled
        "--hidden-import=pyxa.core.watchdog",
        "--hidden-import=pyxa.core.secrets",
    ]
    
    # Data files
    # Format: source;dest
    datas = []
    
    # 1. Assets
    assets_src = ROOT_DIR / "src" / "pyxa" / "assets"
    if assets_src.exists():
        datas.append(f"{assets_src};src/pyxa/assets")
        
    # 2. Frontend Dist (bundled into backend distribution or kept separate?)
    # User said "Add Data: ui/dashboard/dist". 
    # Usually this means we want it accessible to the executable.
    frontend_dist = UI_DIR / "dist"
    if frontend_dist.exists():
        datas.append(f"{frontend_dist};ui/dashboard/dist")
    
    # Config/Data dirs (Empty but needed)
    # We might create them in the dist folder manually
    
    args = [
        entry_point,
        "--name=PyXA",
        "--noconfirm",
        "--clean",
        "--onedir", # Use onedir for faster startup and debug, request implied "Add Data" structure
        # "--onefile", # User plan mentioned onefile, but prompt implies complex structure. 
        # "Output: Organize everything into dist/PyXA_Release" suggests onedir is better for manual organization.
        # But if user requested bundling, let's stick to standard.
        # Let's use --onedir for now as it's safer for assets.
        f"--distpath={ROOT_DIR / 'dist'}",
        f"--workpath={ROOT_DIR / 'build'}",
    ] + hidden_imports
    
    for d in datas:
        args.append(f"--add-data={d}")
        
    PyInstaller.__main__.run(args)

def organize_release():
    """Move build artifacts to final release folder."""
    print("[BUILD] Organizing Release...")
    
    # PyInstaller output
    built_dir = ROOT_DIR / "dist" / "PyXA"
    
    if not built_dir.exists():
        print("[BUILD] ❌ PyInstaller output not found.")
        sys.exit(1)
        
    # Move to PyXA_Release
    # Setup structure
    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
        
    shutil.copytree(built_dir, DIST_DIR)
    
    # Create necessary runtime folders
    (DIST_DIR / "data").mkdir(exist_ok=True)
    (DIST_DIR / "logs").mkdir(exist_ok=True)
    
    print(f"[BUILD] ✅ Build Complete! Artifacts in {DIST_DIR}")

if __name__ == "__main__":
    print("=======================================")
    print("   PyXA Production Build Pipeline      ")
    print("=======================================")
    
    clean_dist()
    # build_frontend() # Commented out by default to save time if no Node env, un-comment for full build
    # Check if we should run frontend build
    if "--skip-frontend" not in sys.argv:
        build_frontend()
        
    build_backend()
    organize_release()
