import numpy as np
import sounddevice as sd

fs_list = [24000, 44100, 48000]
channels_list = [1, 2]

print(f"Default devices: {sd.default.device}")

def test_tone(fs, ch):
    print(f"Testing {fs}Hz {ch}ch...")
    duration = 0.5
    t = np.linspace(0, duration, int(fs * duration), endpoint=False)
    tone = 0.5 * np.sin(2 * np.pi * 440 * t)
    
    if ch == 2:
        tone = np.stack([tone, tone], axis=1)
        
    try:
        sd.play(tone, fs, blocking=True)
        print("  OK")
    except Exception as e:
        print(f"  FAILED: {e}")

for fs in fs_list:
    for ch in channels_list:
        test_tone(fs, ch)
