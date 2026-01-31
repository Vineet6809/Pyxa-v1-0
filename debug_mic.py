"""
Standalone Microphone Debugger
Tests RealtimeSTT directly to verify hardware access.
"""
import sys
import os
import time

print("[DEBUG] Importing RealtimeSTT...")
try:
    from RealtimeSTT import AudioToTextRecorder
    print("[DEBUG] RealtimeSTT imported successfully.")
except ImportError as e:
    print(f"[ERROR] RealtimeSTT missing: {e}")
    sys.exit(1)

def main():
    print("[DEBUG] Initializing Recorder (Please wait)...")
    try:
        recorder = AudioToTextRecorder(
            model="tiny.en",
            language="en",
            spinner=True,
            debug_mode=True  # Force library debug logs
        )
        print("[DEBUG] Recorder initialized.")
        print("[DEBUG] PLEASE SPEAK NOW (Listening for 10 seconds)...")
        
        start_time = time.time()
        while time.time() - start_time < 10:
            text = recorder.text()
            if text:
                print(f"[Captured] '{text}'")
            time.sleep(0.1)
            
        print("[DEBUG] Test Complete.")
        recorder.shutdown()
        
    except Exception as e:
        print(f"[ERROR] Recorder failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
