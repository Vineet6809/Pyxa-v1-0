"""
PyXA IPC Module - Inter-Process Communication with Godot Avatar

This module provides the ZeroMQ bridge between:
- Python (Brain): LLM, Logic, Windows API calls
- Godot 4 (Body): Avatar rendering, animations

Protocol: ZeroMQ REQ/REP over TCP
Endpoint: 127.0.0.1:5555
"""

from pyxa.ipc.godot_bridge import (
    MessageType,
    AvatarState,
    GodotMessage,
    GodotBridge,
    godot_bridge,
    create_agent_ipc_callback,
)

__all__ = [
    "MessageType",
    "AvatarState",
    "GodotMessage",
    "GodotBridge",
    "godot_bridge",
    "create_agent_ipc_callback",
]
