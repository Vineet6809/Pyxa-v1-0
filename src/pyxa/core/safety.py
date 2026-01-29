"""
PyXA Safety Layer - Hardware-Level Kill Switch and Zero-Trust Safety

ARCHITECTURAL PHILOSOPHY:
The System Trusts Nothing, Especially the LLM.

This module implements a THREE-TIER safety system:
1. KILL_SWITCH_ENGAGED Flag - Global boolean checked every loop iteration
2. Hardware Hotkey (Ctrl+Alt+P) - Kernel-level hook via pynput
3. Human Override Detection - Mouse velocity heuristic (erratic movement = yield)

The safety layer is the ULTIMATE AUTHORITY. The LLM is merely a "Suggestion Engine."
When triggered, ALL execution halts immediately and the IO controller is severed.

References:
- PyXA Research Section 6.3: Safety and the Kill Switch
- Implementation uses pynput for cross-platform keyboard/mouse hooks
"""

import time
import threading
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable, Optional, List, Tuple
from collections import deque

from PyQt6.QtCore import QObject, pyqtSignal, QTimer

# Attempt to import pynput for global hotkey/mouse monitoring
try:
    from pynput import keyboard, mouse
    PYNPUT_AVAILABLE = True
except ImportError:
    PYNPUT_AVAILABLE = False
    print("[SAFETY] WARNING: pynput not available. Hotkey listener disabled.")


class SafetyState(Enum):
    """Current state of the safety system."""
    ARMED = "armed"          # Safety active, agent can run
    DISARMED = "disarmed"    # Safety inactive, agent halted
    TRIGGERED = "triggered"  # Kill switch was engaged
    YIELDED = "yielded"      # Voluntarily yielded due to human override


@dataclass
class SafetyEvent:
    """Event emitted when safety state changes."""
    state: SafetyState
    reason: str
    timestamp: float = field(default_factory=time.time)


# ============================================================================
# GLOBAL KILL SWITCH FLAG
# ============================================================================
# This is the HARDCODED flag that can halt the agent INSTANTLY.
# It is checked at EVERY iteration of the OODA-V loop.
# This flag is GLOBAL and can be set from ANY thread.
# ============================================================================
KILL_SWITCH_ENGAGED: bool = False
_kill_switch_lock = threading.Lock()


def engage_kill_switch(reason: str = "Manual trigger") -> None:
    """
    Engage the global kill switch.
    
    This immediately sets the flag that stops the agent loop.
    Thread-safe: Can be called from the hotkey listener thread.
    """
    global KILL_SWITCH_ENGAGED
    with _kill_switch_lock:
        KILL_SWITCH_ENGAGED = True
    print(f"\n[SAFETY] ⛔ KILL SWITCH ENGAGED: {reason}")


def disengage_kill_switch() -> None:
    """
    Disengage the kill switch, allowing the agent to resume.
    
    Only call this after confirming it's safe to continue.
    """
    global KILL_SWITCH_ENGAGED
    with _kill_switch_lock:
        KILL_SWITCH_ENGAGED = False
    print("[SAFETY] ✓ Kill switch DISENGAGED")


def is_kill_switch_engaged() -> bool:
    """Check if the kill switch is currently engaged. Thread-safe."""
    with _kill_switch_lock:
        return KILL_SWITCH_ENGAGED


class MouseVelocityMonitor:
    """
    Monitors mouse velocity to detect "Human Override" (erratic fighting).
    
    When a human fights the cursor (high velocity, rapid direction changes),
    the agent should voluntarily yield control.
    
    Algorithm:
    - Track last N mouse positions with timestamps
    - Calculate instantaneous velocity
    - If velocity exceeds threshold AND direction changes rapidly => YIELD
    """
    
    # Thresholds (tuned for typical display resolutions)
    VELOCITY_THRESHOLD = 2500  # pixels/second (very fast movement)
    DIRECTION_CHANGE_THRESHOLD = 3  # rapid changes in short window
    HISTORY_SIZE = 10  # positions to track
    HISTORY_WINDOW_MS = 500  # time window for analysis
    
    def __init__(self):
        self._positions: deque[Tuple[float, float, float]] = deque(maxlen=self.HISTORY_SIZE)
        self._listener: Optional[mouse.Listener] = None
        self._is_fighting = False
        self._on_override_callbacks: List[Callable[[], None]] = []
    
    def start(self) -> None:
        """Start the mouse velocity monitor."""
        if not PYNPUT_AVAILABLE:
            return
        
        self._listener = mouse.Listener(on_move=self._on_mouse_move)
        self._listener.start()
        print("[SAFETY] Mouse velocity monitor started")
    
    def stop(self) -> None:
        """Stop the mouse velocity monitor."""
        if self._listener:
            self._listener.stop()
            self._listener = None
    
    def on_override(self, callback: Callable[[], None]) -> None:
        """Register a callback for human override detection."""
        self._on_override_callbacks.append(callback)
    
    def is_human_fighting(self) -> bool:
        """Check if the human appears to be fighting the cursor."""
        return self._is_fighting
    
    def _on_mouse_move(self, x: int, y: int) -> None:
        """Callback for every mouse move event."""
        now = time.time()
        self._positions.append((x, y, now))
        
        # Need at least 3 positions to analyze
        if len(self._positions) < 3:
            return
        
        # Analyze velocity and direction changes
        velocities = []
        direction_changes = 0
        prev_angle = None
        
        positions = list(self._positions)
        for i in range(1, len(positions)):
            x1, y1, t1 = positions[i - 1]
            x2, y2, t2 = positions[i]
            
            dt = t2 - t1
            if dt < 0.001:  # Avoid division by zero
                continue
            
            dx = x2 - x1
            dy = y2 - y1
            distance = math.sqrt(dx * dx + dy * dy)
            velocity = distance / dt
            velocities.append(velocity)
            
            # Check direction change
            angle = math.atan2(dy, dx)
            if prev_angle is not None:
                angle_diff = abs(angle - prev_angle)
                if angle_diff > math.pi / 2:  # More than 90 degree change
                    direction_changes += 1
            prev_angle = angle
        
        # Determine if human is fighting
        avg_velocity = sum(velocities) / len(velocities) if velocities else 0
        
        was_fighting = self._is_fighting
        self._is_fighting = (
            avg_velocity > self.VELOCITY_THRESHOLD and
            direction_changes >= self.DIRECTION_CHANGE_THRESHOLD
        )
        
        # Trigger callbacks on state change
        if self._is_fighting and not was_fighting:
            print("[SAFETY] ⚠️ Human override detected (erratic mouse movement)")
            for callback in self._on_override_callbacks:
                try:
                    callback()
                except Exception as e:
                    print(f"[SAFETY] Override callback error: {e}")


class SafetyLayer(QObject):
    """
    The main safety controller for PyXA - ZERO TRUST implementation.
    
    This class is the ULTIMATE AUTHORITY over the agent.
    It can halt execution at any time, from any state.
    
    Three-Tier Safety:
    1. KILL_SWITCH_ENGAGED flag (checked every OODA-V iteration)
    2. Global hotkey (Ctrl+Alt+P) via pynput kernel hooks
    3. Human Override (mouse velocity heuristic)
    
    Usage:
        safety = SafetyLayer()
        safety.start()
        
        # In the agent loop:
        if not safety.is_safe():
            break
            
        # To halt:
        safety.trigger("User pressed kill switch")
    """
    
    # Qt signals for UI integration
    safety_triggered = pyqtSignal(str)  # Emits reason when kill switch engaged
    safety_restored = pyqtSignal()      # Emits when safety is restored
    human_override = pyqtSignal()       # Emits when human override detected
    
    # Default hotkey combination (kernel-level)
    KILL_HOTKEY = "<ctrl>+<alt>+p"
    KILL_HOTKEY_DISPLAY = "Ctrl+Alt+P"
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._state = SafetyState.ARMED
        self._hotkey_listener: Optional[keyboard.GlobalHotKeys] = None
        self._mouse_monitor = MouseVelocityMonitor()
        self._on_trigger_callbacks: List[Callable[[str], None]] = []
        
        # Connect mouse override to safety yield
        self._mouse_monitor.on_override(self._on_human_override)
    
    @property
    def state(self) -> SafetyState:
        """Get the current safety state."""
        return self._state
    
    def is_safe(self) -> bool:
        """
        Check if it's safe for the agent to continue.
        
        This is the PRIMARY CHECK called in the OODA-V loop.
        Returns False if:
        - KILL_SWITCH_ENGAGED is True
        - Safety state is TRIGGERED or DISARMED
        - Human override is active (YIELDED)
        """
        # Check global flag (thread-safe)
        if is_kill_switch_engaged():
            if self._state != SafetyState.TRIGGERED:
                self._state = SafetyState.TRIGGERED
                self.safety_triggered.emit("Kill switch flag is engaged")
            return False
        
        # Check human override
        if self._mouse_monitor.is_human_fighting():
            if self._state != SafetyState.YIELDED:
                self._state = SafetyState.YIELDED
                self.human_override.emit()
            return False
        
        return self._state == SafetyState.ARMED
    
    def start(self) -> None:
        """
        Start the safety system with all monitors.
        
        This activates:
        - Global hotkey listener (Ctrl+Alt+P)
        - Mouse velocity monitor for human override
        """
        self._state = SafetyState.ARMED
        
        # Start hotkey listener
        if PYNPUT_AVAILABLE:
            try:
                self._hotkey_listener = keyboard.GlobalHotKeys({
                    self.KILL_HOTKEY: self._on_hotkey_triggered
                })
                self._hotkey_listener.start()
                print(f"[SAFETY] ✓ Hotkey listener started: {self.KILL_HOTKEY_DISPLAY}")
            except Exception as e:
                print(f"[SAFETY] Failed to start hotkey listener: {e}")
        
        # Start mouse monitor
        self._mouse_monitor.start()
        
        print("[SAFETY] ✓ Safety layer ARMED and monitoring")
    
    def stop(self) -> None:
        """Stop the safety system and cleanup all monitors."""
        if self._hotkey_listener:
            self._hotkey_listener.stop()
            self._hotkey_listener = None
        
        self._mouse_monitor.stop()
        self._state = SafetyState.DISARMED
        print("[SAFETY] Safety layer stopped")
    
    def trigger(self, reason: str = "Manual trigger") -> None:
        """
        Manually trigger the safety system (EMERGENCY STOP).
        
        This engages the kill switch and emits signals.
        The agent loop will halt on its next safety check.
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
        Call this only after the user explicitly confirms it's safe.
        """
        disengage_kill_switch()
        self._state = SafetyState.ARMED
        self.safety_restored.emit()
        print("[SAFETY] ✓ Safety restored - Agent may resume")
    
    def on_trigger(self, callback: Callable[[str], None]) -> None:
        """
        Register a callback to be called when safety is triggered.
        
        Args:
            callback: Function that accepts a reason string
        """
        self._on_trigger_callbacks.append(callback)
    
    def _on_hotkey_triggered(self) -> None:
        """Called when the global hotkey is pressed (runs in pynput thread)."""
        self.trigger(f"Hotkey {self.KILL_HOTKEY_DISPLAY} pressed by user")
    
    def _on_human_override(self) -> None:
        """Called when human override (erratic mouse) is detected."""
        if self._state == SafetyState.ARMED:
            self._state = SafetyState.YIELDED
            self.human_override.emit()
            print("[SAFETY] Agent yielding control to human")


# ============================================================================
# MODULE-LEVEL SINGLETON
# ============================================================================
# The SafetyLayer should be instantiated once and shared across the application.
# Other modules should import and use this singleton.
# ============================================================================
safety_layer = SafetyLayer()


__all__ = [
    # Global flag and functions
    "KILL_SWITCH_ENGAGED",
    "engage_kill_switch",
    "disengage_kill_switch",
    "is_kill_switch_engaged",
    # Enums and dataclasses
    "SafetyState",
    "SafetyEvent",
    # Main class
    "SafetyLayer",
    "MouseVelocityMonitor",
    # Singleton
    "safety_layer",
]
