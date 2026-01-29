"""
PyXA IPC - Godot Avatar Bridge via ZeroMQ

This module handles communication between Python and the Godot 4 avatar sidecar.

Protocol:
- Transport: ZeroMQ REQ/REP over TCP
- Endpoint: tcp://127.0.0.1:5555
- Format: JSON messages

Message Types:
- state_update: Notify avatar of agent state changes
- animation: Request avatar animation playback
- emotion: Set avatar emotional expression

This is a stub implementation. The ARCHITECT will implement
the actual ZeroMQ socket handling.
"""

import json
from enum import Enum
from typing import Optional, Dict, Any
from dataclasses import dataclass


class MessageType(Enum):
    """Types of messages sent to Godot."""
    STATE_UPDATE = "state_update"
    ANIMATION = "animation"
    EMOTION = "emotion"
    LOOK_AT = "look_at"


class AvatarState(Enum):
    """Avatar states matching agent phases."""
    IDLE = "idle"
    LISTENING = "listening"
    OBSERVING = "observing"
    THINKING = "thinking"
    ACTING = "acting"
    SLEEPING = "sleeping"
    ERROR = "error"


@dataclass
class GodotMessage:
    """A message to send to the Godot sidecar."""
    msg_type: MessageType
    payload: Dict[str, Any]
    
    def to_json(self) -> str:
        """Serialize to JSON string."""
        return json.dumps({
            "type": self.msg_type.value,
            **self.payload
        })
    
    @classmethod
    def state_update(cls, state: AvatarState, context: str = "") -> "GodotMessage":
        """Create a state update message."""
        return cls(
            msg_type=MessageType.STATE_UPDATE,
            payload={"state": state.value, "context": context}
        )
    
    @classmethod
    def animation(cls, name: str, loop: bool = False) -> "GodotMessage":
        """Create an animation request."""
        return cls(
            msg_type=MessageType.ANIMATION,
            payload={"action": "play", "name": name, "loop": loop}
        )
    
    @classmethod
    def emotion(cls, emotion: str, intensity: float = 1.0) -> "GodotMessage":
        """Create an emotion change request."""
        return cls(
            msg_type=MessageType.EMOTION,
            payload={"emotion": emotion, "intensity": intensity}
        )


class GodotBridge:
    """
    ZeroMQ bridge to the Godot 4 avatar sidecar.
    
    This is a STUB implementation. Actual ZeroMQ handling
    requires the ARCHITECT role to implement properly.
    
    Usage:
        bridge = GodotBridge()
        if bridge.connect():
            bridge.send_state_update(AvatarState.OBSERVING)
            bridge.disconnect()
    """
    
    ENDPOINT = "tcp://127.0.0.1:5555"
    TIMEOUT_MS = 3000  # 3 second timeout
    
    def __init__(self):
        self._socket = None
        self._context = None
        self._connected = False
    
    def connect(self) -> bool:
        """
        Attempt to connect to the Godot sidecar.
        
        Returns:
            True if connection successful, False otherwise
            
        Note: This is a STUB. Always returns False until
        ARCHITECT implements ZeroMQ.
        """
        # TODO: ARCHITECT - Implement ZeroMQ connection
        # import zmq
        # try:
        #     self._context = zmq.Context()
        #     self._socket = self._context.socket(zmq.REQ)
        #     self._socket.setsockopt(zmq.RCVTIMEO, self.TIMEOUT_MS)
        #     self._socket.setsockopt(zmq.SNDTIMEO, self.TIMEOUT_MS)
        #     self._socket.connect(self.ENDPOINT)
        #     self._connected = True
        #     return True
        # except Exception as e:
        #     print(f"[IPC] Connection failed: {e}")
        #     return False
        
        print(f"[IPC] STUB: Would connect to {self.ENDPOINT}")
        self._connected = False  # Stub always returns False
        return False
    
    def disconnect(self) -> None:
        """Close the ZeroMQ connection."""
        if self._socket:
            self._socket.close()
            self._socket = None
        if self._context:
            self._context.term()
            self._context = None
        self._connected = False
        print("[IPC] Disconnected from Godot")
    
    def is_connected(self) -> bool:
        """Check if currently connected to Godot."""
        return self._connected
    
    def send(self, message: GodotMessage) -> Optional[Dict[str, Any]]:
        """
        Send a message to Godot and wait for response.
        
        Args:
            message: The GodotMessage to send
            
        Returns:
            Response dict from Godot, or None on error
        """
        if not self._connected:
            # STUB: Log the message that would be sent
            print(f"[IPC] STUB: Would send: {message.to_json()}")
            return {"status": "stub", "message": "Not connected"}
        
        # TODO: ARCHITECT - Implement actual send/recv
        # try:
        #     self._socket.send_string(message.to_json())
        #     response = self._socket.recv_string()
        #     return json.loads(response)
        # except Exception as e:
        #     print(f"[IPC] Send error: {e}")
        #     return None
        
        return None
    
    # === Convenience Methods ===
    
    def send_state_update(self, state: AvatarState, context: str = "") -> bool:
        """
        Update the avatar's state.
        
        Args:
            state: The new AvatarState
            context: Optional context string
            
        Returns:
            True if successful, False otherwise
        """
        msg = GodotMessage.state_update(state, context)
        response = self.send(msg)
        return response is not None and response.get("status") in ("ok", "stub")
    
    def play_animation(self, name: str, loop: bool = False) -> bool:
        """
        Request avatar to play an animation.
        
        Args:
            name: Animation name (e.g., "wave", "nod", "thinking")
            loop: Whether to loop the animation
            
        Returns:
            True if successful, False otherwise
        """
        msg = GodotMessage.animation(name, loop)
        response = self.send(msg)
        return response is not None and response.get("status") in ("ok", "stub")
    
    def set_emotion(self, emotion: str, intensity: float = 1.0) -> bool:
        """
        Set the avatar's emotional expression.
        
        Args:
            emotion: Emotion name (e.g., "happy", "thinking", "confused")
            intensity: Emotion intensity 0.0 to 1.0
            
        Returns:
            True if successful, False otherwise
        """
        msg = GodotMessage.emotion(emotion, intensity)
        response = self.send(msg)
        return response is not None and response.get("status") in ("ok", "stub")


# Module-level singleton
godot_bridge = GodotBridge()


def create_agent_ipc_callback():
    """
    Create a callback function for the AgentLoop to send IPC updates.
    
    Returns:
        A callback function compatible with AgentLoop.set_ipc_callback()
    """
    def callback(phase: str, context: dict) -> None:
        """Send agent phase updates to Godot avatar."""
        # Map agent phases to avatar states
        phase_to_state = {
            "idle": AvatarState.IDLE,
            "observing": AvatarState.OBSERVING,
            "reasoning": AvatarState.THINKING,
            "deciding": AvatarState.THINKING,
            "acting": AvatarState.ACTING,
            "verifying": AvatarState.OBSERVING,
            "self_correcting": AvatarState.ERROR,
            "halted": AvatarState.SLEEPING,
        }
        
        state = phase_to_state.get(phase, AvatarState.IDLE)
        godot_bridge.send_state_update(state, f"Phase: {phase}")
    
    return callback


__all__ = [
    "MessageType",
    "AvatarState",
    "GodotMessage",
    "GodotBridge",
    "godot_bridge",
    "create_agent_ipc_callback",
]
