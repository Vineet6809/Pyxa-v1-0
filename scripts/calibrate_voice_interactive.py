import pyaudiowpatch as pyaudio
import numpy as np
import time
import logging
from faster_whisper import WhisperModel

# Minimal logger
logging.basicConfig(level=logging.ERROR)

def calibrate():
    print("=== PyXA Interactive Voice Calibration ===")
    print("Loading Whisper Model (small.en)... please wait...")
    try:
        model = WhisperModel("small.en", device="cpu", compute_type="int8")
    except Exception as e:
        print(f"Failed to load Whisper: {e}")
        return

    p = pyaudio.PyAudio()
    
    devices = []
    # Find Input Devices
    for i in range(p.get_device_count()):
        dev = p.get_device_info_by_index(i)
        if dev['maxInputChannels'] > 0 and not dev['isLoopbackDevice']:
            devices.append(dev)
            
    if not devices:
        print("No microphones found!")
        return

    print(f"\nFound {len(devices)} microphones. We will test each.")
    
    results = []
    
    for dev in devices:
        # Filter out virtual mappers to save time
        if "Mapper" in dev['name'] or "Driver" in dev['name']:
             continue
             
        print(f"\n---------------------------------------------------")
        print(f"Testing Device [{dev['index']}]: {dev['name']}")
        print(f"---------------------------------------------------")
        print("Step 1: Get ready to say 'Hello this is Vineet'...")
        for k in range(3, 0, -1):
            print(f"{k}...")
            time.sleep(1)
        
        print(">>> RECORDING NOW (3s) <<<")
        
        try:
            rate = int(dev['defaultSampleRate'])
            channels = dev['maxInputChannels']
            
            stream = p.open(format=pyaudio.paInt16,
                            channels=channels,
                            rate=rate,
                            input=True,
                            input_device_index=dev['index'],
                            frames_per_buffer=1024)
            
            frames = []
            for _ in range(0, int(rate / 1024 * 3)): # 3 seconds
                data = stream.read(1024, exception_on_overflow=False)
                frames.append(data)
                
            stream.stop_stream()
            stream.close()
            print(">>> STOPPED. Analyzing (Whisper)...")
            
            raw_data = b"".join(frames)
            audio_np = np.frombuffer(raw_data, dtype=np.int16).astype(np.float32) / 32768.0
            
            # Peak
            peak = np.max(np.abs(audio_np))
            print(f"    Peak Volume: {peak:.4f}")
            
            if peak < 0.005:
                print("    !!! Too quiet. Valid Speech Unlikely.")
                text = "[Silence]"
            else:
                 # Channels handling
                 if channels > 1:
                     audio_np = audio_np.reshape(-1, channels).mean(axis=1)
                 
                 # Transcribe without VAD filter to see raw output
                 segments, info = model.transcribe(audio_np, beam_size=5, vad_filter=False)
                 text = " ".join([segment.text for segment in segments]).strip()
            
            print(f"    HEARD: \"{text}\"")
            print(f"---------------------------------------------------")
            
            results.append({
                "index": dev['index'],
                "name": dev['name'],
                "peak": peak,
                "text": text
            })
            
        except Exception as e:
            print(f"Error testing device: {e}")

    p.terminate()
    
    print("\n\n=== CALIBRATION SUMMARY ===")
    best_index = -1
    for res in results:
        print(f"[{res['index']}] {res['name']}")
        print(f"    Peak: {res['peak']:.4f}")
        print(f"    Heard: \"{res['text']}\"")
        
        # Simple heuristic: Pick first one that heard "Vineet" or "Hello"
        if ("Vineet" in res['text'] or "Hello" in res['text']) and best_index == -1:
            best_index = res['index']

    print("\n---------------------------------------------------")
    if best_index != -1:
        print(f"RECOMMENDATION: Use Device Index {best_index}")
    else:
        print("RECOMMENDATION: None clear. Please pick the index that transcribed best manually.")

if __name__ == "__main__":
    calibrate()
