import asyncio
import logging
import re
import os # Added global import
from typing import Optional

# System TTS (PyWinRT)
import winrt.windows.media.speechsynthesis as speech_synthesis
from winrt.windows.media.playback import MediaPlayer

# Emotional TTS (Local)
from kokoro_onnx import Kokoro

# Hinglish Middleware (Lightweight)
try:
    from indic_transliteration import sanscript
    from indic_transliteration.sanscript import SchemeMap, SCHEMES, transliterate
    XHinglish = True
except ImportError:
    XHinglish = False

import sounddevice as sd
import numpy as np

logger = logging.getLogger("PyXA.Speech")

class HybridSpeechEngine:
    def __init__(self, kokoro_path=None, voices_path=None):
        """
        Initializes the Hybrid Speaker.
        - System Voice: Fast, Low Latency (Winsdk)
        - Emotional Voice: High Quality (Kokoro)
        """
        self.synthesizer = speech_synthesis.SpeechSynthesizer()
        self.media_player = MediaPlayer()
        
        # Resolve Paths
        self.base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) # src/pyxa
        model_dir = os.path.join(self.base_dir, "assets", "models")
        
        if kokoro_path is None:
            kokoro_path = os.path.join(model_dir, "kokoro-v0_19.onnx")
        if voices_path is None:
            # Prefer NPZ (Direct Numpy Load) over JSON for Kokoro v0.3.1
            npz_path = os.path.join(model_dir, "voices.npz")
            json_path = os.path.join(model_dir, "voices.json")
            voices_path = npz_path if os.path.exists(npz_path) else json_path
        
        # Load Kokoro if available
        self.kokoro = None
        self.voice_indic = None # Pre-computed mixed style
        
        try:
            if os.path.exists(kokoro_path) and os.path.exists(voices_path):
                self.kokoro = Kokoro(kokoro_path, voices_path)
                
                # Load Voices directly to mix them
                # voices.npz contains the embedding vectors
                if voices_path.endswith(".npz"):
                     import numpy as np
                     _v = np.load(voices_path, allow_pickle=True)
                     
                     # PyXA 2.0 Research: 60% British (bf_emma) + 40% Hindi (hf_alpha)
                     keys = list(_v.keys())
                     if 'bf_emma' in keys and 'hf_alpha' in keys:
                         style_brit = _v['bf_emma']
                         style_hindi = _v['hf_alpha']
                         
                         DIM = 256
                         try:
                             # Reshape to (N, 1, DIM) so that voice[i] returns (1, DIM)
                             style_brit = style_brit.reshape(-1, 1, DIM)
                             style_hindi = style_hindi.reshape(-1, 1, DIM)
                         except ValueError:
                             logger.warning(f"Voice reshape failed.")

                         # Mix (Weighted Average)
                         # Research Recipe: 0.6 British + 0.4 Hindi
                         min_rows = min(style_brit.shape[0], style_hindi.shape[0])
                         
                         mixed = (style_brit[:min_rows] * 0.6) + (style_hindi[:min_rows] * 0.4)
                         
                         self.voice_indic = mixed.astype(np.float32)
                         logger.info(f"PyXA 2.0 Voice (Neerja-Clone): 60% British + 40% Hindi Created. Shape: {self.voice_indic.shape}")
                     else:
                         logger.warning(f"Voice keys missing for PyXA 2.0 Mix. Need bf_emma, hf_alpha. Available: {keys[:5]}...")
                
                logger.info(f"Kokoro Emotional TTS Loaded from {model_dir}")
            else:
                 logger.warning(f"Kokoro model/voices not found at {model_dir}")
        except Exception as e:
            logger.warning(f"Kokoro TTS init warning: {e}")
            import traceback
            traceback.print_exc()

        # Transliteration is stateless, no init needed for indic-transliteration
        if XHinglish:
             logger.info("Indic Transliteration Loaded (Middleware).")
        else:
             logger.warning("Indic Transliteration NOT loaded.")

    async def speak(self, text: str, emotion: str = "neutral"):
        """
        Speak the text using the appropriate engine.
        Args:
           text: The text to speak (can be Hinglish)
           emotion: "neutral", "happy", "sad", "angry", etc.
        """
        # Default to original text
        processed_text = text

        # PyXA 2.0: Transliteration Middleware (Hinglish -> Hindi Script)
        # Verify valid virtual environment exists
        venv_python = os.path.join(self.base_dir, "..", "..", ".venv_ai4", "Scripts", "python.exe")
        cli_script = os.path.join(self.base_dir, "..", "..", "scripts", "transliterate_cli.py")
        
        if False and os.path.exists(venv_python) and os.path.exists(cli_script):
             try:
                 processed_text = await self._transliterate_offline(text, venv_python, cli_script)
                 logger.info(f"Transliterated: {text} -> {processed_text}")
             except Exception as e:
                 logger.warning(f"Transliteration failed: {e}")
        else:
             # Fallback: Check if indic-transliteration is loaded (Pure Python, already in venv)
             if XHinglish: 
                 # Example: "kya haal hai" -> "क्या हाल है"
                 processed_text = transliterate(text, sanscript.ITRANS, sanscript.DEVANAGARI)
                 logger.info(f"Fallback Transliteration: {text} -> {processed_text}")

        logger.info(f"Speaking ({emotion}): {processed_text}")

        # 2. Engine Selection
        # PyXA 2.0: If emotion is neutral, we try System Voice (Neerja).
        if emotion == "neutral" or self.kokoro is None:
            await self._speak_system(processed_text)
        else:
            await self._speak_emotional(processed_text, emotion)

    async def _transliterate_offline(self, text, python_exe, script_path):
        """Calls external python process to run ai4bharat transliteration"""
        try:
            # We use asyncio.create_subprocess_exec to be non-blocking
            proc = await asyncio.create_subprocess_exec(
                python_exe, script_path,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await proc.communicate(input=text.encode())
            
            if proc.returncode != 0:
                logger.warning(f"Transliteration CLI Error: {stderr.decode()}")
                return text
                
            return stdout.decode().strip()
        except Exception as e:
            logger.error(f"Subprocess Error: {e}")
            return text
            


    async def _speak_system(self, text: str):
        """Uses Windows Native TTS (Winsdk) with smart voice selection"""
        try:
            # 1. Smart Voice Selection (PyXA 2.0: 'Neerja' > 'Ravi' > 'Zira')
            if self.synthesizer.voice is None or "Neerja" not in self.synthesizer.voice.display_name:
                voice_priority = ["Neerja", "Ravi", "Zira", "David"]
                selected_voice = None
                
                all_voices = self.synthesizer.all_voices
                for name in voice_priority:
                    try:
                        # Case insensitive search
                        v = next((v for v in all_voices if name.lower() in v.display_name.lower()), None)
                        if v:
                            selected_voice = v
                            break
                    except Exception:
                        continue
                
                if selected_voice:
                    self.synthesizer.voice = selected_voice
                    logger.info(f"System Voice Selected: {selected_voice.display_name}")

            # 2. Synthesize
            stream = await self.synthesizer.synthesize_text_to_stream_async(text)
            
            # 3. Play
            self.media_player.set_stream_source(stream)
            self.media_player.play()
            
            # Optional: Wait for playback to finish?
            # MediaPlayer is async/event based. Logic to wait is complex without events.
            # For now, fire and forget (or short sleep?)
            # await asyncio.sleep(len(text) * 0.1) # Crude estimation
            
        except Exception as e:
            logger.error(f"System TTS Failed: {e}")

    async def _speak_emotional(self, text: str, emotion: str):
        """Uses Kokoro ONNX"""
        try:
            # Generate Audio (Sync)
            # Use Mixed Indian Voice if available, else fallback to 'af_sarah'
            selected_voice = self.voice_indic if self.voice_indic is not None else "af_sarah"
            
            samples, sample_rate = self.kokoro.create(text, voice=selected_voice, speed=1.0, lang="en-us")
            
            # Ensure 1D float32 for playback
            if len(samples.shape) > 1:
                logger.info(f"Flattening audio shape from {samples.shape}")
                samples = samples.flatten()
                
            logger.info(f"Playing Audio: {samples.shape}, Rate: {sample_rate}")
            
            # Play using SoundDevice
            sd.play(samples, sample_rate)
            sd.wait() 
            
        except Exception as e:
            # Catch ONNX Runtime errors (Tensor Mismatch) and fallback gracefully
            logger.warning(f"Emotional TTS Error (Fallback to System): {e}")
            import traceback
            traceback.print_exc()
            await self._speak_system(text)
