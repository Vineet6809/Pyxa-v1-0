import math
import time
import json
import logging

logger = logging.getLogger("PyXA.Avatar")

class SineWaveAvatar:
    def __init__(self):
        """
        Procedural Animation Engine.
        Uses Math (Sine Waves) instead of Physics.
        """
        self.start_time = time.time()
        self.state = "IDLE"
        self.talking_threshold = 0.05
        
    def process_audio(self, audio_chunk: bytes) -> dict:
        """
        Ingests audio chunk, calculates amplitude, returns Visual State.
        """
        # 1. Calculate Amplitude
        # Assume 16-bit PCM mono/stereo
        import numpy as np
        try:
             # Convert bytes to numpy
             audio_np = np.frombuffer(audio_chunk, dtype=np.int16).astype(np.float32) / 32768.0
             amplitude = np.max(np.abs(audio_np))
             
             # 2. Determine State
             if amplitude > self.talking_threshold:
                 self.state = "TALKING"
             else:
                 self.state = "IDLE"
                 
             # 3. Generate Mathematical Visuals
             # We send the RAW amplitude and Time to Godot.
             # Godot shader/script handles the sine wave rendering using these uniform values.
             # But we can also pre-calculate parameters if Godot is "dumb".
             
             # For Phase 4, we send a "viseme" proxy (amplitude)
             
             return {
                 "type": "avatar_update",
                 "payload": {
                     "state": self.state,
                     "amplitude": float(amplitude),
                     "timestamp": time.time()
                 }
             }

        except Exception as e:
            logger.error(f"Avatar processing error: {e}")
            return None
            
    def get_idle_state(self):
        """Returns the breathing/idle animation state"""
        t = time.time() - self.start_time
        # Bobbing effect
        y_offset = math.sin(t * 2.0) * 0.05
        
        return {
             "type": "avatar_update",
             "payload": {
                 "state": "IDLE",
                 "amplitude": 0.0,
                 "offset_y": y_offset
             }
        }
