import os
import asyncio
import logging
import numpy as np
import sounddevice as sd
from enum import Enum
from typing import Optional

# 1. Hinglish Middleware (indic-transliteration)
try:
    from indic_transliteration import sanscript
    from indic_transliteration.sanscript import SchemeMap, SCHEMES, transliterate
    _HAS_INDIC = True
except ImportError:
    _HAS_INDIC = False

# 2. System TTS (Windows Native)
try:
    import winrt.windows.media.speechsynthesis as speech_synthesis
    from winrt.windows.media.playback import MediaPlayer
    _HAS_WINRT = True
except ImportError:
    _HAS_WINRT = False

# 3. Deep TTS (Kokoro ONNX)
try:
    from kokoro_onnx import Kokoro
    _HAS_KOKORO = True
except ImportError:
    _HAS_KOKORO = False

logger = logging.getLogger("PyXA.TTS")

class TTSMode(Enum):
    AUTO = "auto"
    FAST = "fast"   # System Voice (Neerja/India)
    DEEP = "deep"   # Kokoro (Mixed Accent)

class HinglishProcessor:
    """
    Helper to convert Latin-script Hinglish to Devanagari using indic-transliteration.
    """
    def __init__(self):
        if not _HAS_INDIC:
            logger.warning("HinglishProcessor: indic-transliteration not found. Passthrough active.")

    def process(self, text: str) -> str:
        if not _HAS_INDIC:
            return text
        
        # Heuristic: If text contains no Devanagari (is pure ASCII) and we act as 'Indian',
        # we treat it as Hinglish.
        # Note: SchemeMap.ITRANS is robust for standard chat typing.
        if all(ord(c) < 128 for c in text):
            try:
                # Transliterate ITRANS (Latin) -> Devanagari
                # Note: "kya haal hai" -> "क्य हाल् है"
                converted = transliterate(text, sanscript.ITRANS, sanscript.DEVANAGARI)
                logger.debug(f"Hinglish: '{text}' -> '{converted}'")
                return converted
            except Exception as e:
                logger.error(f"Hinglish Conversion Failed: {e}")
                return text
        return text

class VoiceEngine:
    def __init__(self):
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.model_dir = os.path.join(self.base_dir, "..", "assets", "models")
        self.hinglish = HinglishProcessor()
        
        # --- FAST Engine (WinRT) ---
        self.synthesizer = None
        self.media_player = None
        if _HAS_WINRT:
            try:
                self.synthesizer = speech_synthesis.SpeechSynthesizer()
                self.media_player = MediaPlayer()
                self._setup_fast_voice()
            except Exception as e:
                logger.error(f"WinRT Init Failed: {e}")

        # --- DEEP Engine (Kokoro) ---
        self.kokoro = None
        self.voice_embedding = None
        if _HAS_KOKORO:
            self._setup_deep_voice()

    def _setup_fast_voice(self):
        """Find 'Neerja' or 'India' voices"""
        try:
            voices = speech_synthesis.SpeechSynthesizer.all_voices
            target_voice = None
            
            # Priority: Neerja -> Any India -> Swara -> Default
            for v in voices:
                if "neerja" in v.display_name.lower():
                    target_voice = v
                    break
            
            if not target_voice:
                for v in voices:
                    if "india" in v.display_name.lower():
                        target_voice = v
                        break
                        
            if target_voice:
                self.synthesizer.voice = target_voice
                logger.info(f"FAST Mode: Selected Voice '{target_voice.display_name}'")
            else:
                logger.warning("FAST Mode: No Indian voice found (Check Language Packs). Using default.")
        except Exception as e:
            logger.error(f"FAST Voice Setup Error: {e}")

    def _setup_deep_voice(self):
        """Load Kokoro and Mix Voices (0.6 af_bella + 0.4 hf_alpha)"""
        onnx_path = os.path.join(self.model_dir, "kokoro-v0_19.onnx")
        voices_path = os.path.join(self.model_dir, "voices.npz") # or .bin files folder
        
        # Check if voices.npz exists (Kokoro-ONNX usually uses a simplified way or loads from path)
        # Assuming we have the standard voices.json or similar, but the prompt implies loading from the pack.
        # We will use the standard Kokoro instantiation.
        if os.path.exists(onnx_path) and os.path.exists(voices_path):
            try:
                self.kokoro = Kokoro(onnx_path, voices_path)
                
                # Manual Voice Mixing Logic
                # We need to access the underlying style embeddings if possible, or use get_voice_style if library supports it.
                # Since Kokoro-ONNX 0.3+ supports get_voice_style:
                try:
                    # Load styles
                    style_a = self.kokoro.get_voice_style("af_bella") # US
                    style_b = self.kokoro.get_voice_style("hf_alpha") # Hindi
                    
                    # Mix: 0.6 * A + 0.4 * B
                    # Embeddings are numpy arrays
                    self.voice_embedding = (style_a * 0.6) + (style_b * 0.4)
                    logger.info("DEEP Mode: Voice Mixing Complete (af_bella 0.6 + hf_alpha 0.4)")
                except Exception as e:
                    logger.warning(f"Voice Mixing Failed (voices missing?): {e}. Fallback to default.")
                    self.voice_embedding = "af_sarah" # Fallback
            except Exception as e:
                logger.error(f"DEEP Init Failed: {e}")
        else:
            logger.warning(f"Kokoro model not found at {onnx_path}")

    async def speak(self, text: str, mode: str = "auto"):
        """
        Speak text using Hybrid Engine.
        mode: 'auto', 'fast', 'deep'
        """
        # 1. Transliterate (Always)
        text_to_speak = self.hinglish.process(text)
        
        # 2. Determine Mode
        use_deep = False
        if mode == "deep":
            use_deep = True
        elif mode == "auto":
            # Heuristic: Short commands -> Fast, Long chat -> Deep
            # Threshold: 50 chars or presence of chatty punctuation
            is_long = len(text) > 50
            use_deep = is_long and self.kokoro is not None

        # 3. Execute
        if use_deep and self.kokoro:
            await self._speak_deep(text_to_speak)
        else:
            await self._speak_fast(text_to_speak)

    async def _speak_fast(self, text: str):
        if not self.synthesizer: 
            return
        try:
            stream = await self.synthesizer.synthesize_text_to_stream_async(text)
            self.media_player.set_stream_source(stream)
            self.media_player.play()
        except Exception as e:
            logger.error(f"FAST Speak: {e}")

    async def _speak_deep(self, text: str):
        try:
            # Run blocking generation in executor? 
            # For now, simplistic sync call is okay for single-user local agent
            samples, sample_rate = self.kokoro.create(
                text, 
                voice=self.voice_embedding, 
                speed=1.0, 
                lang="en-us"
            )
            sd.play(samples, sample_rate)
            sd.wait()
        except Exception as e:
            logger.error(f"DEEP Speak: {e}")
            await self._speak_fast(text) # Fallback
