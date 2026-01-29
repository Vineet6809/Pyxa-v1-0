import time
import logging
from pyxa.voice.ears import ear_engine

# Setup logging
logging.basicConfig(level=logging.INFO)

def on_heard(text):
    print(f"\n[TRANSCRIPT] >> {text}\n")

print("Initializing EAR Engine...")
# Just init class (thread starts on start_listening)

print("Starting Listening Loop for 20 seconds...")
print("Please SPEAK into your microphone (or switch code to use_mic=False for system audio)!")

ear_engine.start_listening(on_transcription_callback=on_heard, use_mic=True)

try:
    for i in range(20):
        time.sleep(1)
        print(f".", end="", flush=True)
except KeyboardInterrupt:
    pass

print("\nStopping...")
ear_engine.stop_listening()
print("Done.")
