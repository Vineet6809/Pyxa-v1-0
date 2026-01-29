"""
PyXA Voice Engine - TTS Wrapper for Kokoro ONNX.

Implements local, high-quality Text-to-Speech with custom voice blending.
"""
import os
import sys
import logging
import numpy as np

# Audio playback
try:
    import sounddevice as sd
    AUDIO_AVAILABLE = True
except ImportError:
    AUDIO_AVAILABLE = False
    print("[VOICE] WARNING: sounddevice not installed. Audio output disabled.")

# TTS Engine
try:
    from kokoro_onnx import Kokoro
    KOKORO_AVAILABLE = True
except ImportError:
    KOKORO_AVAILABLE = False
    print("[VOICE] WARNING: kokoro-onnx not installed. TTS disabled.")

logger = logging.getLogger("PyXA.Voice")

class TtsEngine:
    """
    Text-to-Speech Engine using Kokoro ONNX.
    
    Features:
    - Local inference (no GPU required for ONNX, runs on CPU/iGPU efficiently over time).
    - Custom Voice Mixing (60% US / 40% Hindi).
    """

    def __init__(self, item_repo_path: str = None):
        self.kokoro = None
        self.mixed_voice = None
        self.sample_rate = 24000
        
        if not KOKORO_AVAILABLE:
            return

        # Path resolution
        if item_repo_path is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            item_repo_path = os.path.join(base_dir, "assets", "models")
            
        model_path = os.path.join(item_repo_path, "kokoro-v0_19.onnx")
        voices_path = os.path.join(item_repo_path, "voices.json")
        
        if not os.path.exists(model_path) or not os.path.exists(voices_path):
            logger.warning(f"Kokoro model/voices not found at {item_repo_path}")
            return

        try:
            logger.info("Loading Kokoro TTS...")
            self.kokoro = Kokoro(model_path, voices_path)
            
            # Create Mixed Voice (60% US, 40% Hindi)
            # Assuming 'af' (American Female) and 'hf_alpha' (Hindi Female) exist in voices.json
            self._create_mixed_voice("af", "hf_alpha")
            
            logger.info("Kokoro Voice Engine Ready.")
        except Exception as e:
            logger.error(f"Failed to initialize Kokoro: {e}")
            self.kokoro = None

    def _create_mixed_voice(self, primary: str, secondary: str):
        """
        Mixes two voice styles to create a unique blend.
        Ratio: 0.6 Primary + 0.4 Secondary.
        """
        if self.kokoro is None:
            return

        try:
            primary_style = self.kokoro.get_voice_style(primary)
            secondary_style = self.kokoro.get_voice_style(secondary)
            
            # Simple weighted average
            self.mixed_voice = (primary_style * 0.6) + (secondary_style * 0.4)
            logger.info(f"Created mixed voice: 0.6 {primary} + 0.4 {secondary}")
        except Exception as e:
            logger.warning(f"Voice mixing failed ({e}). Falling back to default 'af'.")
            try:
                self.mixed_voice = self.kokoro.get_voice_style("af")
            except:
                pass


    def speak(self, text: str):
        """
        Generate and play speech for the given text.
        This is blocking (plays audio immediately).
        """
        if self.kokoro is None or self.mixed_voice is None:
            logger.warning("[MOCK] TTS Speak: " + text)
            return

        if not AUDIO_AVAILABLE:
            logger.info(f"[SILENT] Speaking: {text}")
            return

        try:
            # Generate audio using the blended style
            audio, _ = self.kokoro.create(
                text,
                voice=self.mixed_voice,
                speed=1.0,
                lang="en-us"
            )
            
            # Play audio
            sd.play(audio, self.sample_rate)
            sd.wait() # Wait until finished
            
        except Exception as e:
            logger.error(f"TTS Synthesis failed: {e}")

# Module singleton
tts_engine = TtsEngine()
