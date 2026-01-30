"""
Download Kokoro TTS Model Files (Robust).
"""
import os
import requests
import shutil
from pathlib import Path

# URLs from hexgrad/Kokoro-82M (Official - Full Set)
MODEL_URL = "https://huggingface.co/hexgrad/Kokoro-82M/resolve/main/kokoro-v0_19.onnx"
# Use direct JSON from official repo to ensure all voices (including Hindi) are present
VOICES_JSON_URL = "https://huggingface.co/hexgrad/Kokoro-82M/resolve/main/voices.json"

def download_file(url, dest):
    print(f"Downloading {url}...")
    try:
        with requests.get(url, stream=True) as r:
            r.raise_for_status()
            total_size = int(r.headers.get('content-length', 0))
            downloaded = 0
            with open(dest, 'wb') as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total_size and downloaded % (1024*1024) < 9000: # Print roughly every 1MB
                        print(f"  {downloaded}/{total_size} bytes ({downloaded/total_size*100:.1f}%)")
        print("\nDownload complete.")
        return True
    except Exception as e:
        print(f"\nError downloading {url}: {e}")
        return False

def convert_voices():
    import numpy as np
    import json
    
    bin_path = "src/pyxa/assets/models/voices-v1.0.bin"
    json_path = "src/pyxa/assets/models/voices.json"
    
    print(f"Converting {bin_path} -> {json_path}")
    try:
        data = np.load(bin_path, allow_pickle=True)
        voices = {k: data[k].tolist() for k in data.files}
        with open(json_path, 'w') as f:
            json.dump(voices, f)
        print("Conversion success.")
    except Exception as e:
        print(f"Conversion failed: {e}")

# Targeted Voice Downloads from onnx-community
VOICES = {
    "af_bella": "https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/main/voices/af_bella.bin",
    "hf_alpha": "https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/main/voices/hf_alpha.bin", 
    "af_sarah": "https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/main/voices/af_sarah.bin"
}

if __name__ == "__main__":
    os.makedirs("src/pyxa/assets/models", exist_ok=True)
    
    # Download Model
    if not os.path.exists("src/pyxa/assets/models/kokoro-v0_19.onnx"):
        if download_file(MODEL_URL, "src/pyxa/assets/models/kokoro-v0_19.onnx"):
            print("Model Downloaded.")
    else:
        print("Model already exists.")

    # Download Individual Voices and Pack into NPZ
    import numpy as np
    packed_voices = {}
    
    for name, url in VOICES.items():
        dest = f"src/pyxa/assets/models/{name}.bin"
        if download_file(url, dest):
            try:
                # Try loading the bin
                # Note: These .bin files are likely numpy arrays or PyTorch tensors saved as numpy
                print(f"Processing {name}...")
                # Attempt standard load first (pickle allowed for simple arrays)
                arr = np.load(dest, allow_pickle=True)
                
                # If it's 0-d array wrapping another array or similar, extract it
                # Ensure it's the correct shape (likely 1D or 2D embedding)
                packed_voices[name] = arr
                print(f"  Loaded {name}: shape {arr.shape}")
            except Exception as e:
                print(f"  Failed to load {name}: {e}")
                # Fallback: maybe raw float32?
                # arr = np.fromfile(dest, dtype=np.float32)
                
    if packed_voices:
        npz_path = "src/pyxa/assets/models/voices.npz"
        np.savez(npz_path, **packed_voices)
        print(f"\nSuccess! Created {npz_path} with keys: {list(packed_voices.keys())}")
    else:
        print("\nFailed to pack any voices.")
    
    print("Done.")
