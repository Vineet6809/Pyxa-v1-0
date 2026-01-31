"""
PyXA Health Check System
Verifies the operational status of the agent's subsystems.
"""
import sys
import os
import importlib
import socket
import logging

# Configure Logging
logging.basicConfig(level=logging.INFO, format="[HEALTH] %(message)s")
logger = logging.getLogger("Health")

# MKL Fix
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
os.environ["OMP_NUM_THREADS"] = "1"


def check_import(module_name: str, friendly_name: str = None) -> bool:
    try:
        importlib.import_module(module_name)
        logger.info(f"✓ {friendly_name or module_name} Installed")
        return True
    except ImportError as e:
        logger.error(f"❌ {friendly_name or module_name} Missing: {e}")
        return False

def check_zmq_port(host="127.0.0.1", port=5555):
    """Check if the Godot Bridge port is free or taken."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind((host, port))
        logger.info(f"✓ Port {port} is FREE (Agent not running)")
        return True
    except OSError:
        logger.info(f"⚠ Port {port} is BUSY (Agent likely running)")
        return False
    finally:
        s.close()

def check_voice_stack():
    """Verify Voice dependencies."""
    logger.info("Checking Voice Stack...")
    
    # 1. RealtimeSTT
    has_stt = check_import("RealtimeSTT", "RealtimeSTT")
    
    # 2. TextBlob (Sentiment)
    has_textblob = check_import("textblob", "TextBlob (Sentiment)")
    
    # 3. Audio Loopback
    has_loopback = check_import("pyaudiowpatch", "WASAPI Loopback")

    if has_stt:
        try:
            from RealtimeSTT import AudioToTextRecorder
            logger.info("✓ RealtimeSTT Class Available")
        except Exception as e:
            logger.error(f"❌ RealtimeSTT Corrupt: {e}")

def main():
    print("════════════════════════════════════════════")
    print("   PyXA Digital Operator - Health Check")
    print("════════════════════════════════════════════")
    
    # 1. Core Imports
    deps = {
        "PyQt6": "UI Framework",
        "zmq": "ZeroMQ (IPC)",
        "winrt.windows.media.ocr": "Windows OCR",
        "pyautogui": "Hands (Control)",
        "lancedb": "Memory (Vector DB)"
    }
    
    all_passed = True
    for mod, name in deps.items():
        if not check_import(mod, name):
            all_passed = False
            
    # 2. Voice Stack
    check_voice_stack()
    
    # 3. Port Check
    # We don't fail if port is busy, we just note it.
    check_zmq_port()
    
    print("════════════════════════════════════════════")
    if all_passed:
        print("[RESULT] System Integrity: STABLE")
        print("You can run 'python run.py' or 'python run_all.py'")
    else:
        print("[RESULT] System Integrity: COMPROMISED")
        print("Please check missing dependencies.")

if __name__ == "__main__":
    main()
