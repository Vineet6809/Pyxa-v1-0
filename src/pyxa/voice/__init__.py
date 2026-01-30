"""
PyXA Voice Module - Phase 4 (RealtimeSTT + Hybrid Speech)

Components:
- Hybrid Speech: Winsdk (System) + Kokoro (Emotional) + AI4Bharat (Hinglish)
- Hearing: RealtimeSTT (Hardware VAD)
"""

from enum import Enum
from .ears import HearingEngine
from .speech import HybridSpeechEngine

class VoiceState(Enum):
    """Current state of the voice system."""
    IDLE = "idle"
    LISTENING = "listening"
    SPEAKING = "speaking"
    PROCESSING = "processing"

__all__ = ["VoiceState", "HearingEngine", "HybridSpeechEngine"]
