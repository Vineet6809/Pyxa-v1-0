"""
PyXA Voice Module - Text-to-Speech and Speech-to-Text

Components:
- TTS: Kokoro-82M (GAN-based, CPU-friendly, RTF ~0.1)
- STT: Faster-Whisper (tiny.en) + Silero VAD

These are preferable over VoxCPM for the i5-1235U due to:
- Kokoro: Single forward pass (GAN) vs iterative diffusion
- Much lower latency for conversational flow
"""

from typing import Optional
from enum import Enum


class VoiceState(Enum):
    """Current state of the voice system."""
    IDLE = "idle"
    LISTENING = "listening"
    SPEAKING = "speaking"
    PROCESSING = "processing"


class TextToSpeech:
    """
    TTS using Kokoro-82M
    
    Placeholder - Model loading will be implemented when needed.
    Designed for CPU inference via ONNX Runtime.
    """
    
    def __init__(self):
        self._model = None
        self._is_loaded = False
    
    def load(self) -> None:
        """Load the Kokoro TTS model."""
        # TODO: Implement Kokoro ONNX loading
        pass
    
    async def speak(self, text: str) -> None:
        """Convert text to speech and play."""
        # TODO: Implement TTS pipeline
        pass


class SpeechToText:
    """
    STT using Faster-Whisper + Silero VAD
    
    Placeholder - Will be implemented for voice commands.
    """
    
    def __init__(self):
        self._model = None
        self._vad = None
    
    def load(self) -> None:
        """Load Whisper and VAD models."""
        # TODO: Implement model loading
        pass
    
    async def listen(self) -> Optional[str]:
        """Listen for voice input and transcribe."""
        # TODO: Implement STT pipeline
        return None


tts = TextToSpeech()
stt = SpeechToText()

__all__ = ["VoiceState", "TextToSpeech", "SpeechToText", "tts", "stt"]
