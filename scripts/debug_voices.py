import os
import numpy as np
import traceback
from kokoro_onnx import Kokoro

def debug():
    base = os.path.abspath("src/pyxa/assets/models")
    p = os.path.join(base, "voices.npz")
    
    print(f"Checking {p}")
    if not os.path.exists(p):
        print("File MISSING")
        return
        
    print(f"Size: {os.path.getsize(p)} bytes")
    
    print("\n--- Test 1: Numpy Load ---")
    try:
        n = np.load(p, allow_pickle=True)
        keys = list(n.keys())
        print(f"Total Keys: {len(keys)}")
        print(f"All Keys: {keys}")
             
        print("Numpy Load: OK")
    except Exception:
        traceback.print_exc()
        print("Numpy Load: FAILED")

    print("\n--- Test 2: Kokoro Init ---")
    try:
        k = Kokoro(os.path.join(base, "kokoro-v0_19.onnx"), p)
        print("Kokoro Init: OK")
    except Exception:
        traceback.print_exc()
        print("Kokoro Init: FAILED")

if __name__ == "__main__":
    debug()
