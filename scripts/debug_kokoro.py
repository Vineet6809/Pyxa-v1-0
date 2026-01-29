from kokoro_onnx import Kokoro
import traceback

model = r"src\pyxa\assets\models\kokoro-v0_19.onnx"
json_path = r"src\pyxa\assets\models\voices.json"
bin_path = r"src\pyxa\assets\models\voices-v1.0.bin"

print("--- Trying JSON ---")
try:
    k = Kokoro(model, json_path)
    print("Success with JSON")
except:
    traceback.print_exc()

print("\n--- Trying BIN ---")
try:
    k = Kokoro(model, bin_path)
    print("Success with BIN")
except:
    traceback.print_exc()
