"""
PyXA Godot Bridge - ZeroMQ IPC for Avatar Communication

ARCHITECTURAL PURPOSE:
PyXA uses a "Sidecar" architecture:
- Python process: Handles cognition (LLM), perception (OCR), safety
- Godot process: Renders the 3D avatar with custom shaders

These processes communicate via ZeroMQ over localhost TCP.

Protocol:
- PyXA (Python) is the PUBLISHER (sends state updates)
- Godot (GDScript) is the SUBSCRIBER (receives and renders)
- Communication is ONE-WAY: Python → Godot
- All messages are JSON serialized

Message Types:
1. STATE_UPDATE  - Agent phase changes (idle, thinking, acting)
2. EMOTION       - Emotional cues for avatar expression
3. ANIMATION     - Trigger specific animations
4. AUDIO_CUE     - Sync with TTS output
5. SHUTDOWN      - Request Godot process to exit gracefully

Default Port: 5555 (configurable)

References:
- PyXA Research Section 7.3: The "Cat" UI (Mini Mode)
- Avatar Model And UI Update.txt: Godot 4 Sidecar architecture
"""

import json
import time
from enum import Enum
from typing import Optional, Callable, Dict, Any
from dataclasses import dataclass, asdict

# ZeroMQ import with graceful fallback
try:
    import zmq
    ZMQ_AVAILABLE = True
except ImportError:
    ZMQ_AVAILABLE = False
    print("[IPC] WARNING: pyzmq not installed. Godot bridge disabled.")


class MessageType(Enum):
    """Types of messages sent to the Godot avatar."""
    STATE_UPDATE = "state_update"    # Agent phase change
    EMOTION = "emotion"              # Emotional expression
    ANIMATION = "animation"          # Trigger animation
    AUDIO_CUE = "audio_cue"          # TTS sync signal
    COMMAND = "command"              # General command
    SHUTDOWN = "shutdown"            # Graceful shutdown


class AgentState(Enum):
    """
    Visual states for the avatar, mapped to animations.
    
    These correspond to the research document's status indicators:
    - Green Pulse: Listening/Wake Word Active
    - Blue Spin: Thinking/Planning
    - Yellow Eye: Observing (OCR/Vision Active)
    """
    IDLE = "idle"                # Neutral floating, gentle bob
    LISTENING = "listening"      # Alert, ears perked (green pulse)
    OBSERVING = "observing"      # Looking around, scanning (yellow eye)
    THINKING = "thinking"        # Concentrated, slight glow (blue spin)
    ACTING = "acting"            # Animated, purposeful movement
    SPEAKING = "speaking"        # Mouth/expression sync
    ERROR = "error"              # Concerned, apologetic expression
    SLEEPING = "sleeping"        # Low-power idle, eyes closed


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
    """
    Message structure for Godot communication.
    
    All messages are serialized to JSON before sending.
    """
    type: str                    # MessageType value
    payload: Dict[str, Any]      # Type-specific data
    timestamp: float             # Unix timestamp
    sequence: int                # Message sequence number
    
    def to_json(self) -> str:
        """Serialize to JSON string."""
        return json.dumps(asdict(self))
    
    @classmethod
    def from_json(cls, json_str: str) -> "IPCMessage":
        """Deserialize from JSON string."""
        data = json.loads(json_str)
        return cls(**data)


class GodotBridge:
    """
    ZeroMQ Publisher for sending state updates to the Godot avatar.
    
    This class manages the communication channel between the Python
    cognitive layer and the Godot rendering layer.
    
    Architecture:
    - PUB/SUB pattern (one-way: Python → Godot)
    - TCP socket on localhost (no network exposure)
    - JSON message serialization
    - Non-blocking sends (fire-and-forget)
    
    Usage:
        bridge = GodotBridge()
        bridge.connect()
        
        # Send state update
        bridge.send_state(AgentState.THINKING)
        
        # Trigger animation
        bridge.send_animation("wave")
        
        # Cleanup
        bridge.disconnect()
    """
    
    DEFAULT_PORT = 5555
    DEFAULT_HOST = "127.0.0.1"
    
    def __init__(
        self, 
        host: str = DEFAULT_HOST, 
        port: int = DEFAULT_PORT
    ):
        """
        Initialize the Godot bridge.
        
        Args:
            host: Hostname (should always be localhost)
            port: TCP port for ZMQ socket
        """
        self._host = host
        self._port = port
        self._endpoint = f"tcp://{host}:{port}"
        
        self._context: Optional[zmq.Context] = None
        self._socket: Optional[zmq.Socket] = None
        self._connected = False
        self._sequence = 0
        
        # Callback for logging/monitoring
        self._on_send_callback: Optional[Callable[[IPCMessage], None]] = None
    
    @property
    def is_connected(self) -> bool:
        """Check if the bridge is connected."""
        return self._connected
    
    @property
    def endpoint(self) -> str:
        """Get the full endpoint URL."""
        return self._endpoint
    
    def connect(self) -> bool:
        """
        Connect to the ZeroMQ endpoint and start the publisher.
        
        Returns:
            True if connected successfully, False otherwise.
        """
        if not ZMQ_AVAILABLE:
            print("[IPC] Cannot connect: pyzmq not available")
            return False
        
        try:
            self._context = zmq.Context()
            self._socket = self._context.socket(zmq.PUB)
            self._socket.bind(self._endpoint)
            self._connected = True
            self._sequence = 0
            
            print(f"[IPC] ✓ Godot bridge connected: {self._endpoint}")
            return True
            
        except zmq.ZMQError as e:
            print(f"[IPC] ❌ Failed to connect: {e}")
            self._cleanup()
            return False
    
    def disconnect(self) -> None:
        """Disconnect and cleanup resources."""
        if self._socket:
            # Send shutdown message before disconnecting
            try:
                self._send_message(
                    MessageType.SHUTDOWN,
                    {"reason": "Python process disconnecting"}
                )
            except:
                pass
        
        self._cleanup()
        print("[IPC] Godot bridge disconnected")
    
    def _cleanup(self) -> None:
        """Internal cleanup of ZMQ resources."""
        if self._socket:
            self._socket.close()
            self._socket = None
        if self._context:
            self._context.term()
            self._context = None
        self._connected = False
    
    def on_send(self, callback: Callable[[IPCMessage], None]) -> None:
        """
        Register a callback called when messages are sent.
        
        Useful for logging or UI updates.
        """
        self._on_send_callback = callback
    
    def _send_message(
        self, 
        msg_type: MessageType, 
        payload: Dict[str, Any]
    ) -> bool:
        """
        Internal method to send a message.
        
        Args:
            msg_type: Type of message
            payload: Message-specific data
            
        Returns:
            True if sent successfully
        """
        if not self._connected or not self._socket:
            return False
        
        self._sequence += 1
        message = IPCMessage(
            type=msg_type.value,
            payload=payload,
            timestamp=time.time(),
            sequence=self._sequence
        )
        
        try:
            json_data = message.to_json()
            self._socket.send_string(json_data, flags=zmq.NOBLOCK)
            
            if self._on_send_callback:
                self._on_send_callback(message)
            
            return True
            
        except zmq.ZMQError as e:
            print(f"[IPC] Send error: {e}")
            return False
    
    # ═══════════════════════════════════════════════════════════════════════
    # HIGH-LEVEL API
    # ═══════════════════════════════════════════════════════════════════════
    
    def send_state(self, state: AgentState) -> bool:
        """
        Send a state update to change the avatar's visual state.
        
        Args:
            state: The new agent state
            
        Returns:
            True if sent successfully
        """
        return self._send_message(
            MessageType.STATE_UPDATE,
            {"state": state.value}
        )
    
    def send_emotion(self, emotion: Emotion, intensity: float = 1.0) -> bool:
        """
        Send an emotional expression update.
        
        Args:
            emotion: The emotion to express
            intensity: Strength of expression (0.0 to 1.0)
            
        Returns:
            True if sent successfully
        """
        return self._send_message(
            MessageType.EMOTION,
            {
                "emotion": emotion.value,
                "intensity": min(1.0, max(0.0, intensity))
            }
        )
    
    def send_animation(
        self, 
        animation_name: str, 
        loop: bool = False,
        speed: float = 1.0
    ) -> bool:
        """
        Trigger a specific animation on the avatar.
        
        Args:
            animation_name: Name of the animation to play
            loop: Whether to loop the animation
            speed: Playback speed multiplier
            
        Returns:
            True if sent successfully
        """
        return self._send_message(
            MessageType.ANIMATION,
            {
                "animation": animation_name,
                "loop": loop,
                "speed": speed
            }
        )
    
    def send_audio_cue(
        self, 
        cue_type: str, 
        duration_ms: Optional[int] = None
    ) -> bool:
        """
        Send an audio synchronization cue.
        
        Used to sync avatar lip-sync or reactions with TTS output.
        
        Args:
            cue_type: Type of cue (start, stop, syllable)
            duration_ms: Expected duration in milliseconds
            
        Returns:
            True if sent successfully
        """
        payload = {"cue": cue_type}
        if duration_ms is not None:
            payload["duration_ms"] = duration_ms
            
        return self._send_message(MessageType.AUDIO_CUE, payload)
    
    def send_command(self, command: str, **kwargs) -> bool:
        """
        Send a generic command to Godot.
        
        Args:
            command: Command name
            **kwargs: Command-specific parameters
            
        Returns:
            True if sent successfully
        """
        return self._send_message(
            MessageType.COMMAND,
            {"command": command, **kwargs}
        )

    def set_visibility(self, visible: bool) -> bool:
        """
        Set avatar visibility.
        Args:
           visible: True to show, False to hide/fade.
        """
        return self._send_message(
            MessageType.COMMAND, 
            {"command": "set_visible", "visible": visible}
        )


def create_agent_loop_callback(bridge: GodotBridge) -> Callable[[str, Dict], None]:
    """
    Factory function to create a callback for the AgentLoop.
    
    This connects the agent loop's phase changes to the Godot bridge,
    mapping phases to avatar states.
    
    Usage:
        bridge = GodotBridge()
        bridge.connect()
        
        callback = create_agent_loop_callback(bridge)
        agent_loop.set_ipc_callback(callback)
    """
    # Map agent phases to avatar states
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
        """Send phase update to Godot avatar."""
        state = PHASE_TO_STATE.get(phase, AgentState.IDLE)
        bridge.send_state(state)
        
        # Send emotion based on context
        if phase == "halted":
            bridge.send_emotion(Emotion.APOLOGETIC)
        elif phase == "deciding":
            bridge.send_emotion(Emotion.FOCUSED)
    
    return callback


# ═══════════════════════════════════════════════════════════════════════
# MODULE-LEVEL SINGLETON
# ═══════════════════════════════════════════════════════════════════════
godot_bridge = GodotBridge()


__all__ = [
    # Enums
    "MessageType",
    "AgentState",
    "Emotion",
    # Classes
    "IPCMessage",
    "GodotBridge",
    # Factory
    "create_agent_loop_callback",
    # Singleton
    "godot_bridge",
]
