"""
PyXA Build Script
Automates the creation of the standalone executable using PyInstaller.
"""

import os
import subprocess
import sys
import shutil

def build():
    print("[PyXA] Starting Build Process...")
    
    # 1. Clean previous build artifacts
    for folder in ["build", "dist"]:
        if os.path.exists(folder):
            print(f"Cleaning {folder}...")
            shutil.rmtree(folder)

    # 2. Verify Spec File
    spec_file = "pyxa.spec"
    if not os.path.exists(spec_file):
        print(f"Error: {spec_file} not found.")
        sys.exit(1)

    # 3. Running PyInstaller
    # Using python -m PyInstaller to ensure we use the current env
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "pyxa.spec",
        "--clean",
        "--noconfirm"
    ]
    
    print(f"Running: {' '.join(cmd)}")
    
    try:
        subprocess.check_call(cmd)
        print("\n[SUCCESS] Build complete.")
        print(f"Artifacts located in: {os.path.abspath('dist/pyxa')}")
    except subprocess.CalledProcessError as e:
        print(f"\n[ERROR] Build failed with code {e.returncode}")
        sys.exit(e.returncode)

if __name__ == "__main__":
    build()
