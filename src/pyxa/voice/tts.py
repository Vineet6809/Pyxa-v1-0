import os
import asyncio
import logging
import numpy as np
import sounddevice as sd
from enum import Enum
from typing import Optional

# System TTS (Windows Native)
try:
    import winrt.windows.media.speechsynthesis as speech_synthesis
    from winrt.windows.media.playback import MediaPlayer
    _HAS_WINRT = True
except ImportError:
    _HAS_WINRT = False

# Deep TTS (Kokoro ONNX)
try:
    from kokoro_onnx import Kokoro
    _HAS_KOKORO = True
except ImportError:
    _HAS_KOKORO = False

# Fallback Transliteration
try:
    from indic_transliteration import sanscript
    from indic_transliteration.sanscript import transliterate
    _HAS_INDIC = True
except ImportError:
    _HAS_INDIC = False

logger = logging.getLogger("PyXA.TTS")

class TTSMode(Enum):
    FAST = "fast"   # System Voice (Neerja/Swara)
    DEEP = "deep"   # Kokoro (Mixed Accent)

class HinglishProcessor:
    def __init__(self, base_dir: str):
        self.base_dir = base_dir
        # Path to the separate Python 3.10 environment with ai4bharat-transliteration
        self.venv_python = os.path.join(base_dir, "..", "..", "..", ".venv_ai4", "Scripts", "python.exe")
        self.cli_script = os.path.join(base_dir, "..", "..", "..", "scripts", "transliterate_cli.py")
        self.use_cli = os.path.exists(self.venv_python) and os.path.exists(self.cli_script)
        
        if self.use_cli:
            logger.info("HinglishProcessor: AI4Bharat CLI detected.")
        elif _HAS_INDIC:
            logger.info("HinglishProcessor: Fallback to indic-transliteration.")
        else:
            logger.warning("HinglishProcessor: No transliteration backend found.")

    def is_hinglish(self, text: str) -> bool:
        # Heuristic: Check for common Hinglish markers or lack of Devanagari while intended for Hindi
        # Simple check: If text is ASCII but we are in an Indian context, assume Hinglish if it's not a standard English command.
        # For PyXA, we treat most casual chat as potential Hinglish.
        # Refined: If text contains no Devanagari chars but is passed to this processor, we try to transliterate.
        return all(ord(c) < 128 for c in text) and len(text) > 3

    async def process(self, text: str) -> str:
        """Converts Hinglish (Latin) to Hindi (Devanagari)"""
        if not self.is_hinglish(text):
            return text

        if self.use_cli:
            return await self._transliterate_cli(text)
        elif _HAS_INDIC:
            # Fallback
            return transliterate(text, sanscript.ITRANS, sanscript.DEVANAGARI)
        return text

    async def _transliterate_cli(self, text: str) -> str:
        try:
            proc = await asyncio.create_subprocess_exec(
                self.venv_python, self.cli_script,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(input=text.encode()), timeout=5.0)
            
            if proc.returncode != 0:
                logger.warning(f"AI4Bharat CLI failed: {stderr.decode()}")
                if _HAS_INDIC:
                     logger.info("Falling back to indic-transliteration.")
                     return transliterate(text, sanscript.ITRANS, sanscript.DEVANAGARI)
                return text
            return stdout.decode().strip() or text
        except Exception as e:
            logger.error(f"Transliteration Error: {e}")
            if _HAS_INDIC:
                 return transliterate(text, sanscript.ITRANS, sanscript.DEVANAGARI)
            return text

class VoiceEngine:
    def __init__(self):
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.model_dir = os.path.join(self.base_dir, "..", "assets", "models")
        self.processor = HinglishProcessor(self.base_dir)
        
        # Initialize FAST Engine
        self.synthesizer = None
        self.media_player = None
        if _HAS_WINRT:
            self.synthesizer = speech_synthesis.SpeechSynthesizer()
            self.media_player = MediaPlayer()
            self._setup_fast_voice()

        # Initialize DEEP Engine
        self.kokoro = None
        self.voice_embedding = None
        if _HAS_KOKORO:
            self._setup_deep_voice()

    def _setup_fast_voice(self):
        """Find 'Neerja' or 'Swara' for System TTS"""
        try:
            voices = speech_synthesis.SpeechSynthesizer.all_voices
            target_voice = None
            
            # Prioritize Neerja (Microsoft India), then Swara, then any Indian English
            priority_list = ["Neerja", "Swara", "Ravi", "Heera", "David"]
            
            for name in priority_list:
                for v in voices:
                    if name.lower() in v.display_name.lower():
                        target_voice = v
                        break
                if target_voice:
                    break
            
            if target_voice:
                self.synthesizer.voice = target_voice
                logger.info(f"FAST Mode: Selected Voice '{target_voice.display_name}'")
            else:
                logger.warning("FAST Mode: Preferred Indian voices not found. Using default.")
        except Exception as e:
            logger.error(f"FAST Voice Setup Failed: {e}")

    def _setup_deep_voice(self):
        """Load Kokoro and Mix Voices (af_bella + hf_alpha)"""
        onnx_path = os.path.join(self.model_dir, "kokoro-v0_19.onnx")
        voices_path = os.path.join(self.model_dir, "voices.npz")
        
        if os.path.exists(onnx_path) and os.path.exists(voices_path):
            try:
                self.kokoro = Kokoro(onnx_path, voices_path)
                
                # Voice Mixing Logic
                # Load the NPZ manually to mix
                data = np.load(voices_path, allow_pickle=True)
                keys = list(data.keys())
                
                # Recipe: 60% af_bella (US) + 40% hf_alpha (Hindi)
                # Note: User requested af_bella. Previous research used bf_emma. Adhering to prompt.
                v1_name = 'af_bella' 
                v2_name = 'hf_alpha'
                
                if v1_name in keys and v2_name in keys:
                    v1 = data[v1_name]
                    v2 = data[v2_name]
                    
                    # Flatten/Reshape if needed (Kokoro expects specific shape usually handled by lib, 
                    # but we are manually creating the embedding)
                    # Embeddings in voices.npz are usually (1, 256) or (N, 256). 
                    # We average them to (1, 256) first if they are stacks.
                    
                    def normalize_voice(v):
                        # If (N, 256), mean pool to (1, 256) or just take first? 
                        # StyleTTS2 style vectors usually work best when averaged if multiple.
                        if len(v.shape) == 2 and v.shape[0] > 1:
                            return np.mean(v, axis=0, keepdims=True)
                        return v
                    
                    v1 = normalize_voice(v1)
                    v2 = normalize_voice(v2)
                    
                    # Mix: 0.6 * v1 + 0.4 * v2
                    self.voice_embedding = (v1 * 0.6) + (v2 * 0.4)
                    logger.info(f"DEEP Mode: Mixed Voice Created ({v1_name} 0.6 + {v2_name} 0.4)")
                else:
                    logger.warning(f"Deep Voice Mix Failed: Missing {v1_name} or {v2_name}")
                    self.voice_embedding = v1_name if v1_name in keys else "af_sarah"
            except Exception as e:
                logger.error(f"DEEP Voice Setup Failed: {e}")
        else:
            logger.warning(f"Kokoro paths not found: {onnx_path}")

    async def speak(self, text: str, mode: TTSMode = TTSMode.FAST):
        """
        Synthesize speech.
        Auto-detects Hinglish and transliterates.
        """
        # 1. Transliterate if needed
        processed_text = await self.processor.process(text)
        if processed_text != text:
            logger.debug(f"Transliterated: '{text}' -> '{processed_text}'")

        # 2. Dispatch to Engine
        if mode == TTSMode.DEEP and self.kokoro:
            await self._speak_deep(processed_text)
        else:
            await self._speak_fast(processed_text)

    async def _speak_fast(self, text: str):
        if not self.synthesizer:
            logger.error("FAST Engine not available.")
            return

        try:
            stream = await self.synthesizer.synthesize_text_to_stream_async(text)
            self.media_player.set_stream_source(stream)
            self.media_player.play()
        except Exception as e:
            logger.error(f"FAST Speak Error: {e}")

    async def _speak_deep(self, text: str):
        try:
            # Kokoro inference is blocking, run in executor if needed, 
            # but for now we'll keep it simple as it's pretty fast on ONNX.
            # create() returns (samples, sample_rate)
            samples, sample_rate = self.kokoro.create(
                text, 
                voice=self.voice_embedding, 
                speed=1.0, 
                lang="en-us"
            )
            
            # Play
            if len(samples.shape) > 1:
                samples = samples.flatten()
            
            sd.play(samples, sample_rate)
            sd.wait()
        except Exception as e:
            logger.error(f"DEEP Speak Error: {e}")
            # Fallback to FAST
            await self._speak_fast(text)
