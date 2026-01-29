"""
PyXA Core Module - Execution Controller and State Machine

This module contains the "brain" of PyXA:
- ExecutionController: The main loop that coordinates all modules
- StateManager: Tracks agent state and task progress
- KillSwitch: Safety mechanism for immediate termination

⚠️ The LLM integration (Qwen 2.5 3B) is NOT implemented here.
   This is the controller layer that will eventually call the LLM.
"""

from typing import Optional
from enum import Enum
from dataclasses import dataclass
import threading


class AgentState(Enum):
    """Current state of the PyXA agent."""
    IDLE = "idle"           # Waiting for user input
    LISTENING = "listening" # Voice input active
    THINKING = "thinking"   # LLM processing
    EXECUTING = "executing" # Performing an action
    VERIFYING = "verifying" # Checking action result
    ERROR = "error"         # Something went wrong


@dataclass
class ExecutionContext:
    """Context for the current execution cycle."""
    state: AgentState = AgentState.IDLE
    current_task: Optional[str] = None
    last_action: Optional[str] = None
    last_error: Optional[str] = None


class KillSwitch:
    """
    Global safety mechanism to halt all PyXA operations.
    
    Hotkey: Ctrl + F12 (configurable)
    Uses pynput for reliable global hotkey detection.
    """
    
    def __init__(self, hotkey: str = "<ctrl>+<f12>"):
        self._stop_event = threading.Event()
        self._hotkey = hotkey
        self._listener = None
    
    def start(self) -> None:
        """Start listening for the kill switch hotkey."""
        # TODO: Implement pynput listener
        # from pynput import keyboard
        # self._listener = keyboard.GlobalHotKeys({
        #     self._hotkey: self._on_activate
        # })
        # self._listener.start()
        pass
    
    def stop(self) -> None:
        """Stop the kill switch listener."""
        if self._listener:
            self._listener.stop()
    
    def _on_activate(self) -> None:
        """Called when kill switch is triggered."""
        self._stop_event.set()
    
    def is_triggered(self) -> bool:
        """Check if the kill switch has been activated."""
        return self._stop_event.is_set()
    
    def reset(self) -> None:
        """Reset the kill switch after handling."""
        self._stop_event.clear()


class ExecutionController:
    """
    The main orchestrator for PyXA.
    
    Responsibilities:
    - Coordinates Vision, IPC, and Voice modules
    - Implements the Action-Verification-Correction loop
    - Respects the KillSwitch at all times
    """
    
    def __init__(self):
        self.context = ExecutionContext()
        self.kill_switch = KillSwitch()
        self._running = False
    
    async def run_loop(self) -> None:
        """
        Main execution loop.
        
        This loop will eventually:
        1. Check kill switch
        2. Capture screen state (Vision)
        3. Get LLM decision (Brain)
        4. Execute action (Hands)
        5. Verify result (Vision)
        6. Update avatar (IPC)
        """
        self._running = True
        self.kill_switch.start()
        
        while self._running:
            # Safety first
            if self.kill_switch.is_triggered():
                self.context.state = AgentState.IDLE
                break
            
            # TODO: Implement the full loop
            # This is placeholder for Phase 0
            await self._idle_cycle()
    
    async def _idle_cycle(self) -> None:
        """Placeholder idle cycle - just wait."""
        import asyncio
        await asyncio.sleep(0.1)
    
    def stop(self) -> None:
        """Stop the execution loop."""
        self._running = False
        self.kill_switch.stop()


# Module-level instances
kill_switch = KillSwitch()
controller = ExecutionController()

__all__ = [
    "AgentState",
    "ExecutionContext",
    "KillSwitch",
    "ExecutionController",
    "kill_switch",
    "controller",
]
