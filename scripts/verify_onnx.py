import onnxruntime as ort
import sys
import os

model_path = r"d:\new-AI\Pyxa\Pyxa-v1\src\pyxa\assets\models\kokoro-v0_19.onnx"

print(f"Checking model: {model_path}")
if not os.path.exists(model_path):
    print("File not found!")
    sys.exit(1)

try:
    sess = ort.InferenceSession(model_path)
    print("Successfully loaded model!")
    print("Inputs:", [i.name for i in sess.get_inputs()])
except Exception as e:
    print(f"Failed to load model: {e}")
