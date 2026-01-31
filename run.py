"""
PyXA Launcher (Singleton Mode)

Run this script to start the PyXA Digital Operator.
ONLY ONE INSTANCE is allowed at a time - enforced via lock file.
"""

import sys
import os
import atexit
import tempfile

# MKL/OMP Fixes for memory stability
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
os.environ["OMP_NUM_THREADS"] = "1"

# Singleton Lock
LOCK_FILE = os.path.join(tempfile.gettempdir(), "pyxa_instance.lock")

def acquire_lock() -> bool:
    """Try to acquire singleton lock. Returns True if successful."""
    import psutil
    
    if os.path.exists(LOCK_FILE):
        try:
            with open(LOCK_FILE, 'r') as f:
                old_pid = int(f.read().strip())
            
            # Check if old process is still running
            if psutil.pid_exists(old_pid):
                try:
                    proc = psutil.Process(old_pid)
                    if "python" in proc.name().lower():
                        print(f"[PyXA] ❌ Another instance is already running (PID: {old_pid})")
                        print(f"[PyXA] Close that instance first, or delete: {LOCK_FILE}")
                        return False
                except psutil.NoSuchProcess:
                    pass  # Stale lock
        except (ValueError, FileNotFoundError):
            pass  # Invalid lock file
    
    # Write our PID
    with open(LOCK_FILE, 'w') as f:
        f.write(str(os.getpid()))
    
    return True

def release_lock():
    """Release singleton lock on exit."""
    try:
        if os.path.exists(LOCK_FILE):
            with open(LOCK_FILE, 'r') as f:
                lock_pid = int(f.read().strip())
            if lock_pid == os.getpid():
                os.remove(LOCK_FILE)
                print("[PyXA] Lock released.")
    except Exception as e:
        print(f"[PyXA] Lock release error: {e}")

# Register cleanup
atexit.register(release_lock)

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from pyxa.main import main

if __name__ == "__main__":
    if not acquire_lock():
        sys.exit(1)
    
    print("[PyXA] Initializing Digital Operator...")
    main()
