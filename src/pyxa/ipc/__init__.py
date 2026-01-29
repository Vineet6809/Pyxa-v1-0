"""
PyXA IPC Module - Inter-Process Communication with Godot Avatar

This module provides the ZeroMQ bridge between:
- Python (Brain): LLM, Logic, Windows API calls
- Godot 4 (Body): Avatar rendering, animations

Protocol: ZeroMQ REQ/REP over TCP
Endpoint: 127.0.0.1:5555

Message Format (JSON):
    Python -> Godot:
        {"action": "play_animation", "name": "WAVE"}
        {"action": "set_emotion", "emotion": "HAPPY"}
        {"action": "look_at", "x": 500, "y": 300}
    
    Godot -> Python:
        {"status": "ok", "animation_finished": true}
        {"status": "error", "message": "Animation not found"}

⚠️ REQUIRES ARCHITECT ROLE:
   The ZeroMQ protocol design and error handling requires
   the ARCHITECT to ensure reliable IPC with proper timeouts.
"""

import json
from typing import Optional, Dict, Any
from dataclasses import dataclass
from enum import Enum


class AvatarEmotion(Enum):
    """Avatar emotional states mapped to Godot blendshapes."""
    NEUTRAL = "neutral"
    HAPPY = "happy"
    SAD = "sad"
    THINKING = "thinking"
    SURPRISED = "surprised"
    SPEAKING = "speaking"


class AvatarAnimation(Enum):
    """Avatar animations available in Godot."""
    IDLE = "idle"
    WAVE = "wave"
    NOD = "nod"
    SHAKE_HEAD = "shake_head"
    POINT = "point"
    CELEBRATE = "celebrate"


@dataclass
class GodotMessage:
    """Message to/from the Godot sidecar."""
    action: str
    payload: Dict[str, Any]
    
    def to_json(self) -> str:
        return json.dumps({"action": self.action, **self.payload})
    
    @classmethod
    def from_json(cls, data: str) -> "GodotMessage":
        parsed = json.loads(data)
        action = parsed.pop("action", "unknown")
        return cls(action=action, payload=parsed)


class GodotBridge:
    """
    ZeroMQ bridge to the Godot 4 avatar sidecar.
    
    Placeholder - Requires ARCHITECT implementation.
    
    The Godot sidecar is a separate process that:
    - Renders the 3D avatar with per-pixel transparency
    - Handles mouse passthrough via DisplayServer.window_set_mouse_passthrough()
    - Plays animations and updates blendshapes
    """
    
    ENDPOINT = "tcp://127.0.0.1:5555"
    TIMEOUT_MS = 3000  # 3 second timeout for avatar responses
    
    def __init__(self):
        self._socket = None
        self._context = None
        self._connected = False
    
    def connect(self) -> bool:
        """
        Establish connection to Godot sidecar.
        
        Returns:
            True if connection successful, False otherwise
            
        ⚠️ PLACEHOLDER: Always returns False until ARCHITECT implements.
        """
        # TODO: ARCHITECT - Implement ZeroMQ connection
        # import zmq
        # self._context = zmq.Context()
        # self._socket = self._context.socket(zmq.REQ)
        # self._socket.setsockopt(zmq.RCVTIMEO, self.TIMEOUT_MS)
        # self._socket.connect(self.ENDPOINT)
        return False
    
    def disconnect(self) -> None:
        """Close the ZeroMQ connection."""
        if self._socket:
            self._socket.close()
        if self._context:
            self._context.term()
        self._connected = False
    
    def send_command(self, message: GodotMessage) -> Optional[Dict[str, Any]]:
        """
        Send a command to the Godot sidecar and wait for response.
        
        Args:
            message: The GodotMessage to send
            
        Returns:
            Response dict from Godot, or None on timeout/error
        """
        # TODO: ARCHITECT - Implement ZeroMQ send/recv
        return None
    
    # === Convenience Methods ===
    
    def play_animation(self, animation: AvatarAnimation) -> bool:
        """Play a named animation on the avatar."""
        msg = GodotMessage("play_animation", {"name": animation.value})
        response = self.send_command(msg)
        return response is not None and response.get("status") == "ok"
    
    def set_emotion(self, emotion: AvatarEmotion) -> bool:
        """Set the avatar's emotional expression."""
        msg = GodotMessage("set_emotion", {"emotion": emotion.value})
        response = self.send_command(msg)
        return response is not None and response.get("status") == "ok"
    
    def look_at(self, screen_x: int, screen_y: int) -> bool:
        """Make the avatar look at a screen coordinate."""
        msg = GodotMessage("look_at", {"x": screen_x, "y": screen_y})
        response = self.send_command(msg)
        return response is not None and response.get("status") == "ok"
    
    def is_connected(self) -> bool:
        """Check if the bridge is connected to Godot."""
        return self._connected


# Module-level singleton
godot_bridge = GodotBridge()

__all__ = [
    "AvatarEmotion",
    "AvatarAnimation", 
    "GodotMessage",
    "GodotBridge",
    "godot_bridge",
]
