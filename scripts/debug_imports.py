print("Testing Imports...")
try:
    import pyaudiowpatch
    print("pyaudiowpatch: OK")
except Exception as e:
    print(f"pyaudiowpatch: FAIL - {e}")

try:
    import RealtimeSTT
    print("RealtimeSTT: OK")
except Exception as e:
    print(f"RealtimeSTT: FAIL - {e}")

import sys
import os
sys.path.append(os.getcwd())
try:
    from src.pyxa.voice.ears import HearingSystem
    print("HearingSystem Import: OK")
except Exception as e:
    print(f"HearingSystem Import: FAIL - {e}")
