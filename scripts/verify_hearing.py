import logging
import sys
import os
import time

# Setup basic logging
logging.basicConfig(level=logging.INFO)
sys.path.append(os.getcwd())

from src.pyxa.voice.ears import HearingSystem

def test_hearing_init():
    print("--- Testing Hearing System Integration ---")
    
    # Check Imports
    try:
        from RealtimeSTT import AudioToTextRecorder
        print("RealtimeSTT Import: SUCCESS")
    except ImportError:
        print("RealtimeSTT Import: FAILED (Expected if library not installed)")
        return

    # Test Mic Init
    print("\n--- Initializing Microphone Ear ---")
    try:
        ears_mic = HearingSystem(model="tiny.en", use_mic=True, wake_words=["Test"])
        if ears_mic.recorder:
            print("Microphone Ear initialized successfully.")
            ears_mic.stop()
        else:
            print("Microphone Ear failed to initialize recorder.")
    except Exception as e:
        print(f"Microphone Ear Init Error: {e}")

    # Test Loopback Init
    print("\n--- Initializing System Ear (Loopback) ---")
    try:
        ears_sys = HearingSystem(model="tiny.en", use_mic=False)
        if ears_sys.recorder:
            print("System Ear (Loopback) initialized successfully.")
            ears_sys.stop()
        else:
            print("System Ear failed to initialize recorder.")
    except Exception as e:
        print(f"System Ear Init Error: {e}")

if __name__ == "__main__":
    test_hearing_init()
