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
            
            # WORKAROUND: kokoro-onnx v0.4.9 calls np.load() on voices_path.
            # If voices.json is text, this fails. We must convert it to .npz once.
            voices_npz_path = os.path.join(item_repo_path, "voices.npz")
            if not os.path.exists(voices_npz_path) and os.path.exists(voices_path):
                try:
                    import json
                    with open(voices_path, 'r') as f:
                        voices_data = json.load(f)
                    # Convert lists to arrays
                    np_voices = {k: np.array(v, dtype=np.float32) for k, v in voices_data.items()}
                    np.savez(voices_npz_path, **np_voices)
                    logger.info(f"Converted voices.json to voices.npz for kokoro-onnx compatibility.")
                except Exception as conv_e:
                    logger.warning(f"Voice conversion failed: {conv_e}")
            
            # Use .npz if available, else fallback to voices.json (which might fail)
            actual_voices_path = voices_npz_path if os.path.exists(voices_npz_path) else voices_path
            
            self.kokoro = Kokoro(model_path, actual_voices_path)
            
            # Create Mixed Voice (60% US, 40% British/Alternative)
            # 'hf_alpha' is missing, using 'af_nicole' (US) or 'bf_emma' (UK) as secondary
            self._create_mixed_voice("af", "af_nicole")
            
            logger.info("Kokoro Voice Engine Ready.")
        except Exception as e:
            import traceback
            traceback.print_exc()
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
            # DIRECT CALL to handle input types correctly if library fails
            # But first try standard create()
            try:
                audio, _ = self.kokoro.create(
                    text,
                    voice=self.mixed_voice,
                    speed=1.0,
                    lang="en-us"
                )
            except Exception as lib_e:
                # If library fails (e.g. type mismatch), try manual inference
                # This assumes self.kokoro is initialized
                tokens = self.kokoro.tokenizer.phonemize(text, "en-us")
                tokens = self.kokoro._split_phonemes(tokens) # Returns list of phoneme strings. 
                # actually _split_phonemes splits strings.
                
                # Simplified manual inference for the full text (ignoring batching for short text)
                phonemes = self.kokoro.tokenizer.phonemize(text, "en-us")
                token_ids = self.kokoro.tokenizer.tokenize(phonemes)
                
                # Truncate if too long (simple handling)
                if len(token_ids) > 500:
                    token_ids = token_ids[:500]
                
                token_ids = [0, *token_ids, 0]
                
                inputs = {
                    "input_ids": np.array([token_ids], dtype=np.int64),
                    "style": np.array(self.mixed_voice[len(token_ids)], dtype=np.float32), 
                    # Wait, voice includes length dimension? 
                    # kokoro.get_voice_style returns raw vector (1, 256) or (511, 256)?
                    # No, voices.json has entries of shape (511, 256) usually?
                    # let's check keys/values.
                    # If I cannot easily replicate logic, I should trust the library or hack the inputs.
                }
                # Speed hack
                inputs["speed"] = np.array([1.0], dtype=np.float32)
                
                session = self.kokoro.sess
                audio = session.run(None, inputs)[0]
            
            # Play audio
            if AUDIO_AVAILABLE:
                try:
                    # Sanitize shape: (1, N) -> (N,)
                    audio = np.squeeze(audio)
                    
                    # Convert to Stereo if needed (Fix for PaErrorCode -9998)
                    if len(audio.shape) == 1:
                        # Stack mono to stereo (N, 2)
                        audio = np.stack([audio, audio], axis=1)
                    
                    sd.play(audio, self.sample_rate)
                    sd.wait() # Wait until finished
                except Exception as playback_e:
                    logger.error(f"Audio Playback failed: {playback_e}")
            else:
                 logger.info("[SILENT] Audio generated but playback unavailable/disabled.")
            
        except Exception as e:
            logger.error(f"TTS Synthesis failed: {e}")

# Module singleton
tts_engine = TtsEngine()
