import pyaudiowpatch as pyaudio
import time
import numpy as np

def debug_callback(in_data, frame_count, time_info, status):
    data = np.frombuffer(in_data, dtype=np.int16)
    peak = np.max(np.abs(data))
    energy = np.mean(data.astype(np.float32)**2) / (32768.0**2)
    print(f"Peak: {peak} | Energy: {energy:.6f}")
    return (in_data, pyaudio.paContinue)

p = pyaudio.PyAudio()

try:
    wasapi_info = p.get_host_api_info_by_type(pyaudio.paWASAPI)
    default_speakers = p.get_device_info_by_index(wasapi_info["defaultOutputDevice"])
    
    print(f"Default Output Device: {default_speakers['name']}")
    
    if not default_speakers["isLoopbackDevice"]:
        found = False
        for loopback in p.get_loopback_device_info_generator():
            if default_speakers["name"] in loopback["name"]:
                default_speakers = loopback
                found = True
                break
        if not found:
            print("Could not find loopback device!")
            exit(1)
            
    print(f"Opening Loopback on: {default_speakers['name']}")
    
    stream = p.open(format=pyaudio.paInt16,
                    channels=default_speakers["maxInputChannels"],
                    rate=int(default_speakers["defaultSampleRate"]),
                    frames_per_buffer=1024,
                    input=True,
                    input_device_index=default_speakers["index"],
                    stream_callback=debug_callback)
    
    print("Capturing... Play some audio!")
    time.sleep(10)
    
    stream.stop_stream()
    stream.close()
    
except Exception as e:
    print(f"Error: {e}")
finally:
    p.terminate()
