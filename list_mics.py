import pyaudiowpatch as p
pa = p.PyAudio()
print("--- Audio Devices ---")
for i in range(pa.get_device_count()):
    info = pa.get_device_info_by_index(i)
    print(f"{i}: {info['name']} (In: {info['maxInputChannels']})")
pa.terminate()
