import pyaudiowpatch as pyaudio
import numpy as np
import time

def visualize(data):
    """Simple ASCII visualizer for audio volume"""
    peak = np.max(np.abs(np.frombuffer(data, dtype=np.int16)))
    bars = "#" * int((peak / 32768.0) * 50)
    return f"{peak:05d} |{bars}"

def test_device(p, device_info, desc):
    print(f"\n--- Testing {desc}: {device_info['name']} ---")
    try:
        # For Loopback, we must use the device's native rate/channels
        rate = int(device_info['defaultSampleRate'])
        channels = device_info['maxInputChannels']
        
        stream = p.open(format=pyaudio.paInt16,
                        channels=channels,
                        rate=rate,
                        input=True,
                        input_device_index=device_info['index'],
                        frames_per_buffer=1024)
        
        print(f"Stream opened (Rate: {rate}, Ch: {channels}). Listening for 5s...")
        
        has_audio = False
        for i in range(50): # 5 seconds approx
            try:
                data = stream.read(1024, exception_on_overflow=False)
                peak = np.max(np.abs(np.frombuffer(data, dtype=np.int16)))
                if peak > 100:
                    has_audio = True
                if i % 5 == 0:
                    print(visualize(data))
            except Exception as read_e:
                print(f"Read Error: {read_e}")
                break
        
        stream.stop_stream()
        stream.close()
        
        if has_audio:
            print(">>> SUCCESS: Audio detected.")
        else:
            print(">>> WARNING: Silence detected (Volume 0).")
            if "Loopback" in desc:
                print("    (Did you pay music/video? Loopback is silent if system is silent.)")
            
    except Exception as e:
        print(f"Failed to open stream: {e}")

if __name__ == "__main__":
    p = pyaudio.PyAudio()
    
    print("Finding Devices...")
    
    # 1. Test Default Microphone
    try:
        default_mic = p.get_default_input_device_info()
        test_device(p, default_mic, "Microphone (Voice)")
    except Exception as e:
        print(f"No Default Microphone found: {e}")
        
    # 2. Test WASAPI Loopback
    try:
        wasapi = p.get_host_api_info_by_type(pyaudio.paWASAPI)
        default_out = p.get_device_info_by_index(wasapi["defaultOutputDevice"])
        
        loopback = None
        if default_out["isLoopbackDevice"]:
            loopback = default_out
        else:
            for d in p.get_loopback_device_info_generator():
                if default_out["name"] in d["name"]:
                    loopback = d
                    break
        
        if loopback:
            test_device(p, loopback, "System Audio (Loopback)")
        else:
            print("\nCould not find Loopback device for default output.")
            
    except Exception as e:
        print(f"Loopback setup failed: {e}")

    p.terminate()
    print("\nDone.")
