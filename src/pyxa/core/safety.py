"""
PyXA Safety Layer - Kill Switch and Safety Mechanisms

This module implements the safety tier system:
1. KILL_SWITCH_ENGAGED flag - checked every loop iteration
2. Global hotkey listener (Ctrl+Alt+P) - hardware-level halt
3. Human override detection (future)

The safety layer follows the "Zero Trust" paradigm:
The agent can be stopped at ANY time, from ANY state.
"""

import threading
from dataclasses import dataclass
from enum import Enum
from typing import Callable, Optional

from PyQt6.QtCore import QObject, pyqtSignal


class SafetyState(Enum):
    """Current state of the safety system."""
    ARMED = "armed"          # Safety active, agent can run
    DISARMED = "disarmed"    # Safety inactive, agent halted
    TRIGGERED = "triggered"  # Kill switch was engaged


@dataclass
class SafetyEvent:
    """Event emitted when safety state changes."""
    state: SafetyState
    reason: str
    timestamp: float


# === GLOBAL KILL SWITCH FLAG ===
# This is the hardcoded flag that can halt the agent instantly.
# It is checked at every iteration of the OODA-V loop.
KILL_SWITCH_ENGAGED: bool = False


def engage_kill_switch(reason: str = "Manual trigger") -> None:
    """
    Engage the global kill switch.
    
    This immediately sets the flag that stops the agent loop.
    Call this from anywhere to halt execution.
    """
    global KILL_SWITCH_ENGAGED
    KILL_SWITCH_ENGAGED = True
    print(f"[SAFETY] Kill switch ENGAGED: {reason}")


def disengage_kill_switch() -> None:
    """
    Disengage the kill switch, allowing the agent to resume.
    
    Only call this after confirming it's safe to continue.
    """
    global KILL_SWITCH_ENGAGED
    KILL_SWITCH_ENGAGED = False
    print("[SAFETY] Kill switch DISENGAGED")


def is_kill_switch_engaged() -> bool:
    """Check if the kill switch is currently engaged."""
    return KILL_SWITCH_ENGAGED


class SafetyLayer(QObject):
    """
    The main safety controller for PyXA.
    
    Responsibilities:
    - Monitor the KILL_SWITCH_ENGAGED flag
    - Listen for global hotkey (Ctrl+Alt+P)
    - Emit signals when safety state changes
    - Provide is_safe() check for the agent loop
    
    Usage:
        safety = SafetyLayer()
        safety.start()
        
        # In the agent loop:
        if not safety.is_safe():
            break
    """
    
    # Qt signals for UI integration
    safety_triggered = pyqtSignal(str)  # Emits reason when kill switch engaged
    safety_restored = pyqtSignal()      # Emits when safety is restored
    
    # Default hotkey combination
    KILL_HOTKEY = "ctrl+alt+p"
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._state = SafetyState.ARMED
        self._hotkey_listener = None
        self._listener_thread: Optional[threading.Thread] = None
        self._on_trigger_callbacks: list[Callable[[str], None]] = []
    
    @property
    def state(self) -> SafetyState:
        """Get the current safety state."""
        return self._state
    
    def is_safe(self) -> bool:
        """
        Check if it's safe for the agent to continue.
        
        This is the primary check called in the OODA-V loop.
        Returns False if:
        - KILL_SWITCH_ENGAGED is True
        - Safety state is TRIGGERED or DISARMED
        """
        global KILL_SWITCH_ENGAGED
        
        if KILL_SWITCH_ENGAGED:
            if self._state != SafetyState.TRIGGERED:
                self._state = SafetyState.TRIGGERED
                self.safety_triggered.emit("Kill switch flag is engaged")
            return False
        
        return self._state == SafetyState.ARMED
    
    def start(self) -> None:
        """
        Start the safety system, including hotkey listener.
        
        Note: The hotkey listener uses pynput which requires
        the ARCHITECT role to implement properly. This is a stub.
        """
        self._state = SafetyState.ARMED
        print(f"[SAFETY] Safety layer started. Hotkey: {self.KILL_HOTKEY}")
        
        # TODO: ARCHITECT - Implement pynput global hotkey listener
        # from pynput import keyboard
        # self._hotkey_listener = keyboard.GlobalHotKeys({
        #     '<ctrl>+<alt>+p': self._on_hotkey_triggered
        # })
        # self._hotkey_listener.start()
    
    def stop(self) -> None:
        """Stop the safety system and cleanup."""
        if self._hotkey_listener:
            self._hotkey_listener.stop()
            self._hotkey_listener = None
        self._state = SafetyState.DISARMED
        print("[SAFETY] Safety layer stopped")
    
    def trigger(self, reason: str = "Manual trigger") -> None:
        """
        Manually trigger the safety system.
        
        This engages the kill switch and emits signals.
        """
        engage_kill_switch(reason)
        self._state = SafetyState.TRIGGERED
        self.safety_triggered.emit(reason)
        
        # Call registered callbacks
        for callback in self._on_trigger_callbacks:
            try:
                callback(reason)
            except Exception as e:
                print(f"[SAFETY] Callback error: {e}")
    
    def restore(self) -> None:
        """
        Restore the safety system after a trigger.
        
        This disengages the kill switch and allows the agent to resume.
        """
        disengage_kill_switch()
        self._state = SafetyState.ARMED
        self.safety_restored.emit()
    
    def on_trigger(self, callback: Callable[[str], None]) -> None:
        """
        Register a callback to be called when safety is triggered.
        
        Args:
            callback: Function that accepts a reason string
        """
        self._on_trigger_callbacks.append(callback)
    
    def _on_hotkey_triggered(self) -> None:
        """Called when the global hotkey is pressed."""
        self.trigger(f"Hotkey {self.KILL_HOTKEY} pressed")


# Module-level singleton
safety_layer = SafetyLayer()

__all__ = [
    "KILL_SWITCH_ENGAGED",
    "engage_kill_switch",
    "disengage_kill_switch",
    "is_kill_switch_engaged",
    "SafetyState",
    "SafetyEvent",
    "SafetyLayer",
    "safety_layer",
]
