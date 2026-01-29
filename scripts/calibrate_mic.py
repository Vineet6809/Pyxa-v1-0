import pyaudiowpatch as pyaudio
import numpy as np
import time
import wave
import os

def analyze_device(p, device_info):
    name = device_info['name']
    index = device_info['index']
    channels = device_info['maxInputChannels']
    rate = int(device_info['defaultSampleRate'])
    
    print(f"\n[?] Input Device: {name} (Index: {index})")
    print(f"    Rate: {rate}Hz | Channels: {channels}")
    
    try:
        stream = p.open(format=pyaudio.paInt16,
                        channels=channels,
                        rate=rate,
                        input=True,
                        input_device_index=index,
                        frames_per_buffer=1024)
                        
        print(f"    >>> RECORDING 5s... Please speak normally...")
        
        frames = []
        peaks = []
        energies = []
        
        start = time.time()
        while time.time() - start < 5:
            data = stream.read(1024, exception_on_overflow=False)
            frames.append(data)
            
            # Analysis
            audio_np = np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0
            peaks.append(np.max(np.abs(audio_np)))
            energies.append(np.mean(audio_np**2))
            
        stream.stop_stream()
        stream.close()
        
        # Metrics
        avg_peak = np.mean(peaks)
        max_peak = np.max(peaks)
        avg_energy = np.mean(energies)
        noise_floor = np.min(energies) # Estimate noise from quietest frame
        snr = avg_energy / (noise_floor + 1e-9)
        
        print(f"    [?] Max Peak: {max_peak:.4f} (Ideal: >0.1)")
        print(f"    [?] Avg Energy: {avg_energy:.6f}")
        print(f"    [?] Noise Floor: {noise_floor:.6f}")
        print(f"    [?] SNR (approx): {snr:.2f}")
        
        # Recommendation
        score = 0
        if max_peak > 0.05: score += 1
        if max_peak > 0.5: score += 1 # Good volume
        if snr > 10: score += 1
        
        status = "POOR"
        if score >= 1: status = "OK"
        if score >= 3: status = "EXCELLENT"
        
        print(f"    >>> QUALITY: {status}")
        
        return {
            "index": index,
            "name": name,
            "peak": max_peak,
            "energy": avg_energy,
            "noise": noise_floor,
            "score": score
        }
        
    except Exception as e:
        print(f"    !!! Failed to record: {e}")
        return None

if __name__ == "__main__":
    p = pyaudio.PyAudio()
    
    print("=== PyXA Microphone Calibration ===")
    print("This script will record 5s from every input device to find the best one.")
    
    input_devices = []
    info = p.get_host_api_info_by_type(pyaudio.paWASAPI)
    count = info.get('deviceCount')
    
    # Iterate all devices
    for i in range(p.get_device_count()):
        dev = p.get_device_info_by_index(i)
        if dev['maxInputChannels'] > 0: # Is Input
             # Check if Loopback (We want Mics mainly, but list everything)
             # Filter out loopback for now unless requested? User said "both mics"
             # Loopback usually has "Loopback" in name if using pyaudiowpatch specific flag
             # But normal Mics don't.
             if not dev['isLoopbackDevice']:
                 input_devices.append(dev)

    if not input_devices:
        print("No microphones found!")
        exit()
        
    results = []
    
    for dev in input_devices:
        res = analyze_device(p, dev)
        if res:
            results.append(res)
            
    p.terminate()
    
    # Conclusion
    print("\n=== CALIBRATION RESULTS ===")
    if not results:
        print("No data collected.")
    else:
        best_dev = max(results, key=lambda x: x['score'] * 100 + x['energy'])
        print(f"Recoommended Device: {best_dev['name']} (Index {best_dev['index']})")
        
        # Tuning Params
        # Threshold should be slightly above noise floor
        rec_threshold = best_dev['noise'] * 1.5
        if rec_threshold < 0.001: rec_threshold = 0.001
        
        print(f"Recommended Threshold: {rec_threshold:.6f}")
        
        print(f"\nTo apply, update ears.py with:")
        print(f"   input_device_index={best_dev['index']}")
        print(f"   self.energy_threshold = {rec_threshold:.6f}")
