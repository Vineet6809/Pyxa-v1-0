import json
import numpy as np
import os

json_path = "src/pyxa/assets/models/voices.json"
npz_path = "src/pyxa/assets/models/voices.npz"

if os.path.exists(json_path):
    with open(json_path) as f:
        data = json.load(f)
    print("Voices in JSON:", list(data.keys()))
    if 'af' in data:
        print("af type:", type(data['af'][0][0]))

if os.path.exists(npz_path):
    data = np.load(npz_path)
    print("Voices in NPZ:", list(data.keys()))
