"""
Diagnostic Script: Raw Audio Recording
Tests if PyAudio can actually read from the microphone.
"""
import pyaudiowpatch as pyaudio
import wave
import sys

CHUNK = 1024
FORMAT = pyaudio.paInt16
CHANNELS = 1 # Try Mono first (safest)
RATE = 16000 # Standard for Whisper
RECORD_SECONDS = 5
WAVE_OUTPUT_FILENAME = "debug_recording.wav"

def record_audio(device_index):
    p = pyaudio.PyAudio()
    
    print(f"\n[DEBUG] Attempting recording on Device {device_index}...")
    try:
        info = p.get_device_info_by_index(device_index)
        print(f"Device Info: {info['name']} | Channels: {info['maxInputChannels']} | Rate: {info['defaultSampleRate']}")
        
        stream = p.open(format=FORMAT,
                        channels=CHANNELS,
                        rate=RATE,
                        input=True,
                        input_device_index=device_index,
                        frames_per_buffer=CHUNK)

        print("* RECORDING START (Please speak)...")
        frames = []

        for i in range(0, int(RATE / CHUNK * RECORD_SECONDS)):
            data = stream.read(CHUNK)
            frames.append(data)

        print("* RECORDING DONE.")

        stream.stop_stream()
        stream.close()
        p.terminate()

        wf = wave.open(WAVE_OUTPUT_FILENAME, 'wb')
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(p.get_sample_size(FORMAT))
        wf.setframerate(RATE)
        wf.writeframes(b''.join(frames))
        wf.close()
        print(f"[SUCCESS] Saved to {WAVE_OUTPUT_FILENAME}")
        return True

    except Exception as e:
        print(f"[FAILURE] Recording failed: {e}")
        return False
    finally:
        p.terminate()

if __name__ == "__main__":
    # Try Device 1 (Intel Array)
    if not record_audio(1):
        print("\n[RETRY] Device 1 failed. Trying Default (-1)...")
        # Find default input device
        p = pyaudio.PyAudio()
        try:
            def_idx = p.get_default_input_device_info()['index']
            record_audio(def_idx)
        except:
            print("[FAILURE] Could not find default input device.")
