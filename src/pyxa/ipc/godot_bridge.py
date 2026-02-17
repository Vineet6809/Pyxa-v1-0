"""
PyXA Godot Bridge - Native TCP IPC for Avatar Communication

ARCHITECTURAL PURPOSE:
PyXA uses a "Sidecar" architecture:
- Python process: Handles cognition (LLM), perception (OCR), safety
- Godot process: Renders the 3D avatar with custom shaders

These processes communicate via NATIVE TCP over localhost.

Protocol:
- PyXA (Python) is the TCP SERVER (Broadcasts state updates)
- Godot (GDScript) is the TCP CLIENT (Connects and listens)
- Communication is ONE-WAY: Python → Godot (mostly)
- All messages are JSON serialized line-delimited
"""

import json
import time
from enum import Enum
from typing import Optional, Callable, Dict, Any
from dataclasses import dataclass, asdict

# Native TCP Server
from pyxa.ipc.tcp_server import bridge as tcp_bridge

class MessageType(Enum):
    """Types of messages sent to the Godot avatar."""
    STATE_UPDATE = "state_update"    # Agent phase change
    EMOTION = "emotion"              # Emotional expression
    ANIMATION = "animation"          # Trigger animation
    AUDIO_CUE = "audio_cue"          # TTS sync signal
    COMMAND = "command"              # General command
    SHUTDOWN = "shutdown"            # Graceful shutdown


class AgentState(Enum):
    """Visual states for the avatar."""
    IDLE = "idle"
    LISTENING = "listening"
    OBSERVING = "observing"
    THINKING = "thinking"
    ACTING = "acting"
    SPEAKING = "speaking"
    ERROR = "error"
    SLEEPING = "sleeping"


class Emotion(Enum):
    """Emotional expressions for the avatar."""
    NEUTRAL = "neutral"
    HAPPY = "happy"
    CONFUSED = "confused"
    APOLOGETIC = "apologetic"
    EXCITED = "excited"
    FOCUSED = "focused"


@dataclass
class IPCMessage:
    type: str
    payload: Dict[str, Any]
    timestamp: float
    sequence: int
    
    def to_dict(self) -> Dict:
        return asdict(self)


class GodotBridge:
    """
    Native TCP Bridge Wrapper.
    Maintains compatibility with original ZMQ-based API.
    """
    
    def __init__(self):
        self._connected = True # Always "connected" as server is managed via asyncio
    
    @property
    def is_connected(self) -> bool:
        return True # Server is running
    
    def connect(self) -> bool:
        """No-op for native server (started by api.py lifespan)."""
        print("[IPC] ✓ Native TCP Bridge Ready (Waiting for Godot to connect)")
        return True
    
    def disconnect(self) -> None:
        pass
    
    def _send_message(self, msg_type: MessageType, payload: Dict[str, Any]) -> bool:
        """Internal broadcast via TCP Server."""
        try:
            message = {
                "type": msg_type.value,
                "payload": payload,
                "timestamp": time.time()
            }
            tcp_bridge.broadcast(message)
            return True
        except Exception as e:
            print(f"[IPC] Send Error: {e}")
            return False

    # ═══════════════════════════════════════════════════════════════════════
    # HIGH-LEVEL API (Preserved)
    # ═══════════════════════════════════════════════════════════════════════
    
    def send_state(self, state: AgentState) -> bool:
        return self._send_message(MessageType.STATE_UPDATE, {"state": state.value})
    
    def send_emotion(self, emotion: Emotion, intensity: float = 1.0) -> bool:
        return self._send_message(MessageType.EMOTION, {
            "emotion": emotion.value, 
            "intensity": min(1.0, max(0.0, intensity))
        })
    
    def send_animation(self, animation_name: str, loop: bool = False, speed: float = 1.0) -> bool:
        return self._send_message(MessageType.ANIMATION, {
            "animation": animation_name, "loop": loop, "speed": speed
        })
    
    def send_audio_cue(self, cue_type: str, duration_ms: Optional[int] = None) -> bool:
        payload = {"cue": cue_type}
        if duration_ms: payload["duration_ms"] = duration_ms
        return self._send_message(MessageType.AUDIO_CUE, payload)
    
    def send_command(self, command: str, **kwargs) -> bool:
        return self._send_message(MessageType.COMMAND, {"command": command, **kwargs})

    def set_visibility(self, visible: bool) -> bool:
        return self._send_message(MessageType.COMMAND, {"command": "set_visible", "visible": visible})


def create_agent_loop_callback(bridge: GodotBridge) -> Callable[[str, Dict], None]:
    PHASE_TO_STATE = {
        "idle": AgentState.IDLE,
        "observing": AgentState.OBSERVING,
        "orienting": AgentState.THINKING,
        "deciding": AgentState.THINKING,
        "acting": AgentState.ACTING,
        "verifying": AgentState.OBSERVING,
        "self_correcting": AgentState.THINKING,
        "halted": AgentState.ERROR,
    }
    
    def callback(phase: str, context: Dict) -> None:
        state = PHASE_TO_STATE.get(phase, AgentState.IDLE)
        bridge.send_state(state)
        if phase == "halted": bridge.send_emotion(Emotion.APOLOGETIC)
        elif phase == "deciding": bridge.send_emotion(Emotion.FOCUSED)
    
    return callback


# MODULE-LEVEL SINGLETON
godot_bridge = GodotBridge()

__all__ = ["MessageType", "AgentState", "Emotion", "GodotBridge", "create_agent_loop_callback", "godot_bridge"]

