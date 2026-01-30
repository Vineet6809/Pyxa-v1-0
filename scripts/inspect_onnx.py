import onnxruntime as ort
import sys

try:
    path = "src/pyxa/assets/models/kokoro-v0_19.onnx"
    sess = ort.InferenceSession(path, providers=["CPUExecutionProvider"])
    
    print("--- Model Inputs ---")
    for i in sess.get_inputs():
        print(f"Name: {i.name}, Type: {i.type}, Shape: {i.shape}")

    print("\n--- Model Outputs ---")
    for o in sess.get_outputs():
        print(f"Name: {o.name}, Type: {o.type}, Shape: {o.shape}")
        
except Exception as e:
    print(f"Error: {e}")
