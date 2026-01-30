import os
import requests
import numpy as np

# API Endpoint for the voices directory
API_URL = "https://huggingface.co/api/models/onnx-community/Kokoro-82M-v1.0-ONNX/tree/main/voices"
BASE_DOWNLOAD_URL = "https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/main/voices"

DEST_DIR = "src/pyxa/assets/models"

def get_voice_list():
    # Manual file list from https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/tree/main/voices
    # API was unreliable/hanging.
    files = [
        "af_bella.bin", "af_nicole.bin", "af_sarah.bin", "af_sky.bin",
        "am_adam.bin", "am_michael.bin",
        "bf_emma.bin", "bf_isabella.bin",
        "bm_george.bin", "bm_lewis.bin",
        "hf_alpha.bin", "hf_beta.bin",
        "hm_omega.bin", "hm_psi.bin"
    ]
    print(f"Using manual voice list ({len(files)} files).")
    return files

import subprocess

def download_file(filename):
    clean_name = os.path.basename(filename)
    url = f"{BASE_DOWNLOAD_URL}/{clean_name}"
    dest = os.path.join(DEST_DIR, clean_name)
    
    print(f"Downloading {clean_name} (curl)...")
    try:
        # Use curl -L (follow redirects) -o (output) --fail (fail on error)
        subprocess.run(["curl", "-L", "--fail", "-o", dest, url], check=True)
        return dest
    except subprocess.CalledProcessError as e:
        print(f"Error downloading {clean_name}: {e}")
        return None

def pack_voices():
    print("\nPacking voices into NPZ...")
    packed_voices = {}
    
    # List all .bin in dest dir
    for f in os.listdir(DEST_DIR):
        if f.endswith(".bin"):
            path = os.path.join(DEST_DIR, f)
            key = f.replace(".bin", "") # e.g. 'af_bella'
            try:
                # Try raw binary load (float32) first as confirmed by hexdump
                arr = np.fromfile(path, dtype=np.float32)
                # Verify shape? Usually 1D array of embeddings.
                packed_voices[key] = arr
                print(f"  Packed {key} (Shape: {arr.shape})")
            except Exception as e:
                print(f"  Skipped {f}: {e}")
    
    if packed_voices:
        npz_path = os.path.join(DEST_DIR, "voices.npz")
        np.savez(npz_path, **packed_voices)
        print(f"Success! Saved {len(packed_voices)} voices to {npz_path}")
    else:
        print("No voices packed.")

if __name__ == "__main__":
    os.makedirs(DEST_DIR, exist_ok=True)
    
    files = get_voice_list()
    if not files:
        print("No files found. API changed?")
        # Fallback list if API fails
        files = ["af_bella.bin", "af_sarah.bin", "af_sky.bin", "af_nicole.bin", 
                 "hf_alpha.bin", "hf_beta.bin", 
                 "bf_emma.bin", "bf_isabella.bin",
                 "bm_george.bin", "bm_lewis.bin"]
        print(f"Using fallback list: {files}")

    for f in files:
        download_file(f)
        
    pack_voices()
    print("Done.")
