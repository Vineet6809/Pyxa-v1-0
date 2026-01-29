"""
PyXA Agent Loop - The OODA-V Control Loop (Zero-Trust Implementation)

ARCHITECTURAL PHILOSOPHY:
The LLM is a "Suggestion Engine", NOT a controller. 
Every output from the LLM is a HYPOTHESIS that must be VERIFIED.

The OODA-V Loop:
1. OBSERVE  - Capture screen state via OCR/hashing
2. ORIENT   - Process data, build semantic context for LLM
3. DECIDE   - Query LLM for next atomic action (hypothesis)
4. ACT      - Execute action via OS primitives
5. VERIFY   - Confirm expected effect occurred (critical differentiator)

If VERIFY fails → Enter SELF-CORRECTION mode:
- Re-observe the state
- Diagnose the failure via LLM
- Generate corrective action
- Retry (with max retry limit)

This module runs in a QThread to keep the UI responsive.
Safety is checked at EVERY iteration.

References:
- PyXA Research Section 2.2: The OODA-V Loop
- PyXA Research Section 6.1: Action Primitives
- PyXA Research Section 6.2: The Self-Correction Loop
"""

import time
from enum import Enum
from typing import Optional, Callable, Dict, Any, List
from dataclasses import dataclass, field

from PyQt6.QtCore import QThread, pyqtSignal, QMutex, QMutexLocker

from pyxa.core.safety import safety_layer, is_kill_switch_engaged


class AgentPhase(Enum):
    """Current phase of the OODA-V loop."""
    IDLE = "idle"                    # Not running
    OBSERVING = "observing"          # Capturing screen state
    ORIENTING = "orienting"          # Building context for LLM
    DECIDING = "deciding"            # Querying LLM for action
    ACTING = "acting"                # Executing action
    VERIFYING = "verifying"          # Confirming action succeeded
    SELF_CORRECTING = "self_correcting"  # Diagnosing and retrying
    HALTED = "halted"                # Stopped by safety/user


@dataclass 
class ActionPrimitive:
    """
    An atomic action that can be executed.
    
    These are the ONLY operations the agent can perform.
    Each primitive is wrapped in verification logic.
    """
    action_type: str  # click, type, drag, hotkey, wait_for_ui
    params: Dict[str, Any] = field(default_factory=dict)
    description: str = ""
    expected_effect: str = ""  # What VERIFY should look for


@dataclass
class LoopContext:
    """
    Context passed through each phase of the OODA-V loop.
    
    This is the "Working Memory" of a single cycle.
    """
    cycle_count: int = 0
    current_phase: AgentPhase = AgentPhase.IDLE
    
    # OBSERVE phase outputs
    observation: Optional[Dict[str, Any]] = None
    screen_hash: Optional[str] = None  # pHash of current screen
    ocr_data: Optional[Dict[str, Any]] = None
    
    # ORIENT phase outputs  
    semantic_context: Optional[str] = None  # Processed context for LLM
    active_window: Optional[str] = None
    
    # DECIDE phase outputs
    planned_action: Optional[ActionPrimitive] = None
    llm_confidence: float = 0.0  # Log-probability score
    
    # ACT phase outputs
    action_executed: bool = False
    pre_action_hash: Optional[str] = None
    
    # VERIFY phase outputs
    post_action_hash: Optional[str] = None
    verification_passed: bool = False
    
    # SELF-CORRECT phase
    correction_attempts: int = 0
    max_corrections: int = 3
    error_diagnosis: Optional[str] = None


class AgentLoop(QThread):
    """
    The main agent loop running in a separate QThread.
    
    This keeps the UI responsive while the agent runs its OODA-V cycle.
    The loop checks the safety layer at EVERY iteration and can be
    stopped at any time via the kill switch.
    
    Signals:
        phase_changed(str): Emitted when the agent moves to a new phase
        cycle_completed(int): Emitted after each full OODA-V cycle
        error_occurred(str): Emitted when an error happens
        agent_halted(str): Emitted when the agent stops
        action_planned(dict): Emitted when LLM plans an action
        verification_result(bool, str): Emitted after VERIFY phase
    
    Usage:
        loop = AgentLoop()
        loop.phase_changed.connect(update_ui_status)
        loop.start()
        
        # To stop:
        loop.request_stop()
        loop.wait()
    """
    
    # Qt Signals
    phase_changed = pyqtSignal(str)           # AgentPhase name
    cycle_completed = pyqtSignal(int)         # Cycle count
    error_occurred = pyqtSignal(str)          # Error message
    agent_halted = pyqtSignal(str)            # Reason for halt
    action_planned = pyqtSignal(dict)         # Planned action details
    verification_result = pyqtSignal(bool, str)  # (passed, details)
    
    # Timing constants (placeholder delays)
    # In production, these are replaced by actual inference/capture times
    OBSERVE_DELAY = 0.5    # Screen capture + fast OCR
    ORIENT_DELAY = 0.3     # Context building
    DECIDE_DELAY = 1.0     # LLM inference
    ACT_DELAY = 0.2        # Action execution
    VERIFY_DELAY = 0.5     # Post-action verification
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._stop_requested = False
        self._paused = False
        self._mutex = QMutex()
        self._context = LoopContext()
        
        # Callbacks for IPC (Godot avatar)
        self._ipc_callback: Optional[Callable[[str, Dict], None]] = None
        
        # Action handlers (to be implemented by ExecutionController)
        self._action_handlers: Dict[str, Callable[[Dict], bool]] = {}
    
    def set_ipc_callback(self, callback: Callable[[str, Dict], None]) -> None:
        """
        Set a callback for IPC state updates (e.g., to Godot avatar).
        
        The callback receives (phase_name, context_dict) and should
        send updates to external systems.
        """
        self._ipc_callback = callback
    
    def register_action_handler(
        self, 
        action_type: str, 
        handler: Callable[[Dict], bool]
    ) -> None:
        """
        Register a handler for an action primitive.
        
        Args:
            action_type: The action type (click, type, etc.)
            handler: Function that executes the action, returns success bool
        """
        self._action_handlers[action_type] = handler
    
    def request_stop(self) -> None:
        """Request the loop to stop gracefully after current phase."""
        with QMutexLocker(self._mutex):
            self._stop_requested = True
    
    def request_pause(self) -> None:
        """Pause the loop (can resume later)."""
        with QMutexLocker(self._mutex):
            self._paused = True
    
    def request_resume(self) -> None:
        """Resume a paused loop."""
        with QMutexLocker(self._mutex):
            self._paused = False
    
    def _should_stop(self) -> bool:
        """Check if we should stop the loop."""
        with QMutexLocker(self._mutex):
            return self._stop_requested
    
    def _is_paused(self) -> bool:
        """Check if the loop is paused."""
        with QMutexLocker(self._mutex):
            return self._paused
    
    def _notify_phase(self, phase: AgentPhase) -> None:
        """Update phase and notify all listeners."""
        self._context.current_phase = phase
        self.phase_changed.emit(phase.value)
        
        # Send IPC update if callback registered
        if self._ipc_callback:
            try:
                self._ipc_callback(phase.value, {
                    "cycle": self._context.cycle_count,
                    "action": self._context.planned_action.description 
                             if self._context.planned_action else None,
                })
            except Exception as e:
                print(f"[AGENT] IPC callback error: {e}")
    
    def run(self) -> None:
        """
        Main thread entry point - runs the OODA-V loop.
        
        The loop continues until:
        - stop is requested
        - kill switch is engaged
        - human override detected
        - an unrecoverable error occurs
        """
        print("[AGENT] ═══════════════════════════════════════")
        print("[AGENT] Agent loop starting (OODA-V)")
        print("[AGENT] ═══════════════════════════════════════")
        
        self._stop_requested = False
        self._paused = False
        self._context = LoopContext()
        
        try:
            while not self._should_stop():
                # ═══════════════════════════════════════════════
                # SAFETY CHECK (Every Iteration - Non-Negotiable)
                # ═══════════════════════════════════════════════
                if is_kill_switch_engaged() or not safety_layer.is_safe():
                    self._notify_phase(AgentPhase.HALTED)
                    reason = "Kill switch engaged" if is_kill_switch_engaged() else "Safety check failed"
                    self.agent_halted.emit(reason)
                    print(f"[AGENT] ⛔ HALTED: {reason}")
                    break
                
                # Handle pause
                while self._is_paused() and not self._should_stop():
                    time.sleep(0.1)
                
                if self._should_stop():
                    break
                
                # ═══════════════════════════════════════════════
                # OODA-V CYCLE
                # ═══════════════════════════════════════════════
                self._context.cycle_count += 1
                print(f"\n[AGENT] ─── Cycle {self._context.cycle_count} ───")
                
                # 1. OBSERVE
                self._notify_phase(AgentPhase.OBSERVING)
                self._observe()
                if self._should_stop(): break
                
                # 2. ORIENT
                self._notify_phase(AgentPhase.ORIENTING)
                self._orient()
                if self._should_stop(): break
                
                # 3. DECIDE
                self._notify_phase(AgentPhase.DECIDING)
                self._decide()
                if self._should_stop(): break
                
                # 4. ACT
                self._notify_phase(AgentPhase.ACTING)
                self._act()
                if self._should_stop(): break
                
                # 5. VERIFY (The Critical Differentiator)
                self._notify_phase(AgentPhase.VERIFYING)
                success = self._verify()
                
                if not success:
                    # ═══════════════════════════════════════════
                    # SELF-CORRECTION MODE
                    # ═══════════════════════════════════════════
                    if self._context.correction_attempts < self._context.max_corrections:
                        self._notify_phase(AgentPhase.SELF_CORRECTING)
                        self._self_correct()
                        # The self-correct method will re-enter the loop
                    else:
                        print(f"[AGENT] ⚠️ Max correction attempts ({self._context.max_corrections}) reached")
                        self.error_occurred.emit("Action verification failed after max retries")
                        self._context.correction_attempts = 0
                
                # Cycle complete
                self.cycle_completed.emit(self._context.cycle_count)
                self.verification_result.emit(
                    self._context.verification_passed,
                    "Action verified successfully" if self._context.verification_passed 
                    else "Verification failed"
                )
                
        except Exception as e:
            error_msg = f"Agent loop error: {e}"
            print(f"[AGENT] ❌ {error_msg}")
            import traceback
            traceback.print_exc()
            self.error_occurred.emit(error_msg)
        
        finally:
            self._notify_phase(AgentPhase.IDLE)
            print(f"[AGENT] ═══════════════════════════════════════")
            print(f"[AGENT] Agent loop stopped after {self._context.cycle_count} cycles")
            print(f"[AGENT] ═══════════════════════════════════════")
    
    # ═══════════════════════════════════════════════════════════════════════
    # OODA-V PHASE IMPLEMENTATIONS
    # ═══════════════════════════════════════════════════════════════════════
    
    def _observe(self) -> None:
        """
        OBSERVE phase: Capture current screen state.
        
        Real implementation will:
        - Capture screenshot via mss
        - Run fast OCR (PaddleOCR) for UI elements
        - Calculate pHash for state comparison
        - Extract accessibility tree if available
        """
        print("[AGENT] 👁️ OBSERVE: Capturing screen state...")
        time.sleep(self.OBSERVE_DELAY)  # Placeholder
        
        self._context.observation = {
            "timestamp": time.time(),
            "screen_captured": True,
            "placeholder": True,
        }
        self._context.screen_hash = f"hash_{int(time.time())}"
        print(f"[AGENT]    Screen hash: {self._context.screen_hash}")
    
    def _orient(self) -> None:
        """
        ORIENT phase: Build semantic context for the LLM.
        
        Real implementation will:
        - Parse OCR results into structured data
        - Identify active window and focus
        - Apply PII redaction (Presidio/DataFog)
        - Build the "Sanitized View" for LLM
        """
        print("[AGENT] 🧭 ORIENT: Building semantic context...")
        time.sleep(self.ORIENT_DELAY)  # Placeholder
        
        self._context.semantic_context = "Placeholder context for LLM"
        self._context.active_window = "Unknown Application"
        print(f"[AGENT]    Active window: {self._context.active_window}")
    
    def _decide(self) -> None:
        """
        DECIDE phase: Query LLM for the next atomic action.
        
        Real implementation will:
        - Build prompt with semantic context
        - Query local LLM (Qwen-3) via llama.cpp
        - Parse structured JSON response
        - Validate action against safety rules
        - Calculate confidence score
        """
        print("[AGENT] 🧠 DECIDE: Querying LLM for action...")
        time.sleep(self.DECIDE_DELAY)  # Placeholder
        
        # Placeholder action
        self._context.planned_action = ActionPrimitive(
            action_type="noop",
            params={},
            description="No operation (placeholder)",
            expected_effect="No change expected"
        )
        self._context.llm_confidence = 0.85
        
        self.action_planned.emit({
            "type": self._context.planned_action.action_type,
            "description": self._context.planned_action.description,
            "confidence": self._context.llm_confidence
        })
        print(f"[AGENT]    Planned: {self._context.planned_action.description}")
        print(f"[AGENT]    Confidence: {self._context.llm_confidence:.2%}")
    
    def _act(self) -> None:
        """
        ACT phase: Execute the planned action.
        
        Real implementation will:
        - Store pre-action screen hash
        - Execute atomic action via OS primitives
        - Log the action for audit trail
        """
        print("[AGENT] ⚡ ACT: Executing action...")
        
        # Store pre-action hash for verification
        self._context.pre_action_hash = self._context.screen_hash
        
        action = self._context.planned_action
        if action and action.action_type in self._action_handlers:
            # Execute via registered handler
            handler = self._action_handlers[action.action_type]
            self._context.action_executed = handler(action.params)
        else:
            # No handler or noop - just simulate
            time.sleep(self.ACT_DELAY)
            self._context.action_executed = True
        
        print(f"[AGENT]    Executed: {self._context.action_executed}")
    
    def _verify(self) -> bool:
        """
        VERIFY phase: Confirm the action had the expected effect.
        
        This is the CRITICAL DIFFERENTIATOR of PyXA.
        
        Real implementation will:
        - Capture post-action screenshot
        - Calculate new pHash
        - Compare with expected state
        - Check for error dialogs/popups
        
        Returns:
            True if verification passed, False otherwise
        """
        print("[AGENT] ✓ VERIFY: Checking action result...")
        time.sleep(self.VERIFY_DELAY)  # Placeholder
        
        # Simulate verification (placeholder always passes)
        self._context.post_action_hash = f"hash_{int(time.time())}"
        
        # In real implementation: compare pre/post hashes
        # If action was "click Save", verify save dialog appeared
        hash_changed = self._context.pre_action_hash != self._context.post_action_hash
        
        # Placeholder: assume success
        self._context.verification_passed = True
        
        status = "✅ PASSED" if self._context.verification_passed else "❌ FAILED"
        print(f"[AGENT]    Verification: {status}")
        
        return self._context.verification_passed
    
    def _self_correct(self) -> None:
        """
        SELF-CORRECT phase: Diagnose failure and generate corrective action.
        
        This is entered when VERIFY fails.
        
        Real implementation will:
        - Take fresh screenshot
        - Query LLM with failure context
        - LLM diagnoses: "I clicked X but Y appeared instead"
        - Generate new action plan
        - Re-enter OODA-V cycle
        """
        self._context.correction_attempts += 1
        print(f"[AGENT] 🔄 SELF-CORRECT: Attempt {self._context.correction_attempts}/{self._context.max_corrections}")
        
        # Placeholder diagnosis
        self._context.error_diagnosis = (
            f"Action '{self._context.planned_action.description if self._context.planned_action else 'unknown'}' "
            f"did not produce expected effect. Screen state unchanged."
        )
        print(f"[AGENT]    Diagnosis: {self._context.error_diagnosis}")


# ═══════════════════════════════════════════════════════════════════════
# MODULE-LEVEL SINGLETON
# ═══════════════════════════════════════════════════════════════════════
agent_loop = AgentLoop()


__all__ = [
    "AgentPhase",
    "ActionPrimitive",
    "LoopContext",
    "AgentLoop",
    "agent_loop",
]
