"""
Download Kokoro TTS Model Files (Robust).
"""
import os
import requests
import shutil
from pathlib import Path

# URLs from thewh1teagle/kokoro-onnx release v0.3.1
MODEL_URL = "https://huggingface.co/onnx-community/Kokoro-82M-ONNX/resolve/main/onnx/model.onnx"
VOICES_BIN_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/v0.3.1/voices-v1.0.bin"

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
                    if total_size:
                        print(f"\r  {downloaded}/{total_size} bytes ({downloaded/total_size*100:.1f}%)", end='')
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

if __name__ == "__main__":
    os.makedirs("src/pyxa/assets/models", exist_ok=True)
    
    # Download Model
    if download_file(MODEL_URL, "src/pyxa/assets/models/kokoro-v0_19.onnx"):
        print("Model OK.")
    
    # Download Voices Bin
    if download_file(VOICES_BIN_URL, "src/pyxa/assets/models/voices-v1.0.bin"):
        convert_voices()
    
    print("Done.")
