"""
PyXA Agent Loop - The OODA-V Control Loop

This module implements the core agent loop that runs in a QThread:
- Observe: Capture screen state
- Orient/Reason: Process observations
- Decide: Plan next action
- Act: Execute action
- Verify: Confirm action succeeded

The loop respects the SafetyLayer at every iteration.
Currently uses time.sleep() placeholders for each phase.
"""

import time
from enum import Enum
from typing import Optional, Callable
from dataclasses import dataclass, field

from PyQt6.QtCore import QThread, pyqtSignal, QMutex, QMutexLocker

from pyxa.core.safety import safety_layer, is_kill_switch_engaged


class AgentPhase(Enum):
    """Current phase of the OODA-V loop."""
    IDLE = "idle"
    OBSERVING = "observing"
    REASONING = "reasoning"
    DECIDING = "deciding"
    ACTING = "acting"
    VERIFYING = "verifying"
    SELF_CORRECTING = "self_correcting"
    HALTED = "halted"


@dataclass
class LoopContext:
    """Context passed through each phase of the OODA-V loop."""
    cycle_count: int = 0
    current_phase: AgentPhase = AgentPhase.IDLE
    observation: Optional[dict] = None
    decision: Optional[dict] = None
    action_result: Optional[dict] = None
    verification_passed: bool = False
    error: Optional[str] = None


class AgentLoop(QThread):
    """
    The main agent loop running in a separate QThread.
    
    This keeps the UI responsive while the agent runs its OODA-V cycle.
    The loop checks the safety layer at every iteration and can be
    stopped at any time via the kill switch.
    
    Signals:
        phase_changed: Emitted when the agent moves to a new phase
        cycle_completed: Emitted after each full OODA-V cycle
        error_occurred: Emitted when an error happens
        agent_halted: Emitted when the agent stops (safety or completion)
    
    Usage:
        loop = AgentLoop()
        loop.phase_changed.connect(update_ui)
        loop.start()
        
        # To stop:
        loop.request_stop()
        loop.wait()
    """
    
    # Qt Signals
    phase_changed = pyqtSignal(str)      # AgentPhase name
    cycle_completed = pyqtSignal(int)    # Cycle count
    error_occurred = pyqtSignal(str)     # Error message
    agent_halted = pyqtSignal(str)       # Reason for halt
    
    # Timing constants (placeholder delays in seconds)
    OBSERVE_DELAY = 1.0
    REASON_DELAY = 1.0
    DECIDE_DELAY = 1.0
    ACT_DELAY = 1.0
    VERIFY_DELAY = 1.0
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._stop_requested = False
        self._mutex = QMutex()
        self._context = LoopContext()
        self._ipc_callback: Optional[Callable[[str, dict], None]] = None
    
    def set_ipc_callback(self, callback: Callable[[str, dict], None]) -> None:
        """
        Set a callback for IPC state updates.
        
        The callback receives (phase_name, context_dict) and should
        send updates to the Godot avatar.
        """
        self._ipc_callback = callback
    
    def request_stop(self) -> None:
        """Request the loop to stop gracefully."""
        with QMutexLocker(self._mutex):
            self._stop_requested = True
    
    def _should_stop(self) -> bool:
        """Check if we should stop the loop."""
        with QMutexLocker(self._mutex):
            return self._stop_requested
    
    def _notify_phase(self, phase: AgentPhase) -> None:
        """Update phase and notify listeners."""
        self._context.current_phase = phase
        self.phase_changed.emit(phase.value)
        
        # Send IPC update if callback registered
        if self._ipc_callback:
            try:
                self._ipc_callback(phase.value, {
                    "cycle": self._context.cycle_count,
                    "observation": self._context.observation,
                })
            except Exception as e:
                print(f"[AGENT] IPC callback error: {e}")
    
    def run(self) -> None:
        """
        Main thread entry point - runs the OODA-V loop.
        
        The loop continues until:
        - stop is requested
        - kill switch is engaged
        - an unrecoverable error occurs
        """
        print("[AGENT] Agent loop starting...")
        self._stop_requested = False
        self._context = LoopContext()
        
        try:
            while not self._should_stop():
                # === SAFETY CHECK (every iteration) ===
                if is_kill_switch_engaged() or not safety_layer.is_safe():
                    self._notify_phase(AgentPhase.HALTED)
                    self.agent_halted.emit("Kill switch engaged")
                    break
                
                # === OODA-V CYCLE ===
                self._context.cycle_count += 1
                
                # 1. OBSERVE
                self._notify_phase(AgentPhase.OBSERVING)
                self._observe()
                
                if self._should_stop():
                    break
                
                # 2. ORIENT/REASON
                self._notify_phase(AgentPhase.REASONING)
                self._reason()
                
                if self._should_stop():
                    break
                
                # 3. DECIDE
                self._notify_phase(AgentPhase.DECIDING)
                self._decide()
                
                if self._should_stop():
                    break
                
                # 4. ACT
                self._notify_phase(AgentPhase.ACTING)
                self._act()
                
                if self._should_stop():
                    break
                
                # 5. VERIFY
                self._notify_phase(AgentPhase.VERIFYING)
                success = self._verify()
                
                if not success:
                    # Self-correction loop
                    self._notify_phase(AgentPhase.SELF_CORRECTING)
                    self._self_correct()
                
                # Cycle complete
                self.cycle_completed.emit(self._context.cycle_count)
                
        except Exception as e:
            error_msg = f"Agent loop error: {e}"
            print(f"[AGENT] {error_msg}")
            self.error_occurred.emit(error_msg)
        
        finally:
            self._notify_phase(AgentPhase.IDLE)
            print(f"[AGENT] Agent loop stopped after {self._context.cycle_count} cycles")
    
    # === OODA-V PHASE IMPLEMENTATIONS (Placeholders) ===
    
    def _observe(self) -> None:
        """
        OBSERVE phase: Capture current screen state.
        
        Placeholder: Sleeps for OBSERVE_DELAY seconds.
        Real implementation will:
        - Capture screenshot via mss
        - Run fast OCR (PaddleOCR or Windows.Media.Ocr)
        - Calculate perceptual hash
        """
        time.sleep(self.OBSERVE_DELAY)
        self._context.observation = {
            "timestamp": time.time(),
            "placeholder": True,
        }
    
    def _reason(self) -> None:
        """
        ORIENT/REASON phase: Process observations.
        
        Placeholder: Sleeps for REASON_DELAY seconds.
        Real implementation will:
        - Parse OCR results
        - Identify active window
        - Build semantic context for LLM
        """
        time.sleep(self.REASON_DELAY)
    
    def _decide(self) -> None:
        """
        DECIDE phase: Plan the next action.
        
        Placeholder: Sleeps for DECIDE_DELAY seconds.
        Real implementation will:
        - Query local LLM (Qwen 2.5 3B)
        - Parse structured action output
        - Validate action against safety rules
        """
        time.sleep(self.DECIDE_DELAY)
        self._context.decision = {
            "action": "noop",
            "placeholder": True,
        }
    
    def _act(self) -> None:
        """
        ACT phase: Execute the planned action.
        
        Placeholder: Sleeps for ACT_DELAY seconds.
        Real implementation will:
        - Execute atomic action (click, type, etc.)
        - Log the action for audit trail
        """
        time.sleep(self.ACT_DELAY)
        self._context.action_result = {
            "executed": True,
            "placeholder": True,
        }
    
    def _verify(self) -> bool:
        """
        VERIFY phase: Confirm action succeeded.
        
        Placeholder: Sleeps and returns True.
        Real implementation will:
        - Capture post-action screenshot
        - Compare pHash with expected state
        - Return False if verification fails
        """
        time.sleep(self.VERIFY_DELAY)
        self._context.verification_passed = True
        return True
    
    def _self_correct(self) -> None:
        """
        SELF-CORRECT phase: Handle verification failure.
        
        Placeholder: Logs the failure.
        Real implementation will:
        - Analyze why action failed
        - Generate corrective action plan
        - Re-enter the OODA-V cycle
        """
        print(f"[AGENT] Self-correction triggered at cycle {self._context.cycle_count}")
        self._context.error = "Verification failed (placeholder)"


# Module-level instance
agent_loop = AgentLoop()

__all__ = [
    "AgentPhase",
    "LoopContext",
    "AgentLoop",
    "agent_loop",
]
