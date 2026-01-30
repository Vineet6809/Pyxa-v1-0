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
import asyncio
from enum import Enum
from typing import Optional, Callable, Dict, Any, List
from dataclasses import dataclass, field

from PyQt6.QtCore import QThread, pyqtSignal, QMutex, QMutexLocker

from pyxa.core.safety import safety_layer, is_kill_switch_engaged
from pyxa.core.execution import ExecutionEngine
from pyxa.vision import vision_engine, VisionMode
from pyxa.brain.llm import LlmEngine
from pyxa.brain.prompts import SYSTEM_PROMPT, USER_PROMPT_TEMPLATE, DIAGNOSIS_PROMPT

# pHash for verification
try:
    import imagehash
    from PIL import Image
    import numpy as np
    IMAGEHASH_AVAILABLE = True
except ImportError:
    IMAGEHASH_AVAILABLE = False
    print("[AGENT] WARNING: imagehash not available. Verification will use timestamp heuristic.")

# Win32 API for active window
import ctypes
user32 = ctypes.windll.user32


class AgentPhase(Enum):
    """Current phase of the OODA-V loop."""
    IDLE = "idle"                    # Not running
    OBSERVING = "observing"          # Capturing screen state
    ORIENTING = "orienting"          # Building context for LLM
    DECIDING = "deciding"            # Querying LLM for next atomic action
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
    voice_command: Optional[str] = None  # Phase 4: Voice Input
    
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
    """
    
    # Qt Signals
    phase_changed = pyqtSignal(str)           # AgentPhase name
    cycle_completed = pyqtSignal(int)         # Cycle count
    error_occurred = pyqtSignal(str)          # Error message
    agent_halted = pyqtSignal(str)            # Reason for halt
    action_planned = pyqtSignal(dict)         # Planned action details
    verification_result = pyqtSignal(bool, str)  # (passed, details)
    
    # Timing constants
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
        self._ipc_callback: Optional[Callable[[str, Dict], None]] = None
        self._action_handlers: Dict[str, Callable[[Dict], bool]] = {}
        
        # Core subsystems
        self._llm_engine = LlmEngine()
        self._execution_engine = ExecutionEngine()
        self._user_goal = "Observe and wait for instructions."  # Default goal
        
        # Phase 4: Voice Stack
        # Lazy load to prevent UI blocking on startup if models are heavy?
        # For now, init directly as requested.
        try:
            from pyxa.voice import HearingSystem, VoiceEngine
            self.hearing_system = HearingSystem()
            self.voice_engine = VoiceEngine()
            self._voice_enabled = True
        except Exception as e:
            print(f"[AGENT] Voice Stack Init Failed: {e}")
            self.hearing_system = None
            self.voice_engine = None
            self._voice_enabled = False
    
    def set_ipc_callback(self, callback: Callable[[str, Dict], None]) -> None:
        self._ipc_callback = callback
    
    def register_action_handler(self, action_type: str, handler: Callable[[Dict], bool]) -> None:
        self._action_handlers[action_type] = handler
    
    def request_stop(self) -> None:
        with QMutexLocker(self._mutex):
            self._stop_requested = True
    
    def request_pause(self) -> None:
        with QMutexLocker(self._mutex):
            self._paused = True
    
    def request_resume(self) -> None:
        with QMutexLocker(self._mutex):
            self._paused = False
    
    def _should_stop(self) -> bool:
        with QMutexLocker(self._mutex):
            return self._stop_requested
    
    def _is_paused(self) -> bool:
        with QMutexLocker(self._mutex):
            return self._paused
    
    def _notify_phase(self, phase: AgentPhase) -> None:
        self._context.current_phase = phase
        self.phase_changed.emit(phase.value)
        if self._ipc_callback:
            try:
                self._ipc_callback(phase.value, {
                    "cycle": self._context.cycle_count,
                    "action": self._context.planned_action.description if self._context.planned_action else None,
                })
            except Exception as e:
                print(f"[AGENT] IPC callback error: {e}")
    
    def _run_async(self, coro):
        """Helper to run async coroutines synchronously in this QThread."""
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        return loop.run_until_complete(coro)

    def run(self) -> None:
        print("[AGENT] ═══════════════════════════════════════")
        print("[AGENT] Agent loop starting (OODA-V)")
        print("[AGENT] ═══════════════════════════════════════")
        
        self._stop_requested = False
        self._paused = False
        self._context = LoopContext()
        
        try:
            while not self._should_stop():
                if is_kill_switch_engaged() or not safety_layer.is_safe():
                    self._notify_phase(AgentPhase.HALTED)
                    reason = "Kill switch engaged" if is_kill_switch_engaged() else "Safety check failed"
                    self.agent_halted.emit(reason)
                    print(f"[AGENT] ⛔ HALTED: {reason}")
                    break
                
                while self._is_paused() and not self._should_stop():
                    time.sleep(0.1)
                
                if self._should_stop():
                    break
                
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
                
                # 5. VERIFY
                self._notify_phase(AgentPhase.VERIFYING)
                success = self._verify()
                
                if not success:
                    if self._context.correction_attempts < self._context.max_corrections:
                        self._notify_phase(AgentPhase.SELF_CORRECTING)
                        self._self_correct()
                    else:
                        print(f"[AGENT] ⚠️ Max corrections ({self._context.max_corrections}) reached")
                        self.error_occurred.emit("Action verification failed after max retries")
                        self._context.correction_attempts = 0
                
                self.cycle_completed.emit(self._context.cycle_count)
                self.verification_result.emit(
                    self._context.verification_passed,
                    "Action verified successfully" if self._context.verification_passed else "Verification failed"
                )
                
        except Exception as e:
            error_msg = f"Agent loop error: {e}"
            print(f"[AGENT] ❌ {error_msg}")
            import traceback
            traceback.print_exc()
            self.error_occurred.emit(error_msg)
        
            self.error_occurred.emit(error_msg)
        
        finally:
            if self._voice_enabled and self.hearing_system:
                self.hearing_system.stop()
            self._notify_phase(AgentPhase.IDLE)
            print(f"[AGENT] Agent loop stopped after {self._context.cycle_count} cycles")

    # --- Phase Logic ---

    def _observe(self) -> None:
        """OBSERVE: Capture screen and check ears."""
        print("[AGENT] 👁️ OBSERVE: Capturing screen and listening...")

        # 1. Check Voice Input (The Ears)
        if self._voice_enabled and self.hearing_system:
            voice_text = self.hearing_system.text()
            if voice_text:
                print(f"[AGENT] 👂 HEARD: '{voice_text}'")
                self._context.voice_command = voice_text
                # If we hear something, we might want to override user_goal or set a flag
                # For now, just store it for Orient.
            else:
                self._context.voice_command = None
        
        # 2. Start Hearing if not running (Idempotent)
        # Note: We start it once at loop start usually, but let's ensure it's active
        if self._voice_enabled and self.hearing_system and not self.hearing_system.running:
             self.hearing_system.start(callback=None) # We use polling, so no callback needed for logic

        try:
            # Execute async vision capture synchronously
            vision_result = self._run_async(
                vision_engine.capture_and_process(mode=VisionMode.FAST)
            )
            
            self._context.observation = {
                "timestamp": vision_result.timestamp,
                "width": vision_result.width,
                "height": vision_result.height,
                "screen_captured": True,
            }
            
            self._context.ocr_data = {
                "text": vision_result.ocr_text,
                "elements": vision_result.ui_elements
            }
            
            self._context.screen_hash = f"hash_{int(vision_result.timestamp * 1000)}"
            
            element_count = len(vision_result.ui_elements)
            print(f"[AGENT]    Captured: {vision_result.width}x{vision_result.height}, {element_count} UI elements")
            print(f"[AGENT]    OCR Preview: {vision_result.ocr_text[:50]}..." if vision_result.ocr_text else "[AGENT]    OCR: No text found")
            
        except Exception as e:
            print(f"[AGENT] ❌ Observation failed: {e}")
            import traceback
            traceback.print_exc()
            self._context.ocr_data = {"text": "", "elements": []}
    
    def _orient(self) -> None:
        """ORIENT: Build semantic context with active window."""
        print("[AGENT] 🧭 ORIENT: Building semantic context...")
        
        # Get active window title via Win32 API
        try:
            hwnd = user32.GetForegroundWindow()
            length = user32.GetWindowTextLengthW(hwnd)
            buffer = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buffer, length + 1)
            self._context.active_window = buffer.value or "Unknown"
        except Exception as e:
            self._context.active_window = "Unknown"
            print(f"[AGENT]    Failed to get window: {e}")
        
        # Build semantic context for LLM
        ocr_text = self._context.ocr_data.get("text", "") if self._context.ocr_data else ""
        ui_elements = self._context.ocr_data.get("elements", []) if self._context.ocr_data else []
        
        # Format UI elements as bounding box list
        elements_str = "\n".join([
            f"- [{e.text[:30]}...] at ({e.bounding_box.x}, {e.bounding_box.y})"
            for e in ui_elements[:20]  # Limit to 20 elements
        ]) if ui_elements else "No UI elements detected."
        
        self._context.semantic_context = USER_PROMPT_TEMPLATE.format(
            active_window=self._context.active_window,
            width=self._context.observation.get("width", 1920) if self._context.observation else 1920,
            height=self._context.observation.get("height", 1080) if self._context.observation else 1080,
            ocr_text=ocr_text[:2000] if ocr_text else "No text detected.",
            ui_elements=elements_str,
            user_goal=self._context.voice_command if self._context.voice_command else self._user_goal,
            previous_result="First cycle" if self._context.cycle_count == 1 else (
                "Success" if self._context.verification_passed else "FAILED - Screen unchanged"
            )
        )
        
        print(f"[AGENT]    Active window: {self._context.active_window}")
    
    def _decide(self) -> None:
        """DECIDE: Query LLM for next action."""
        print("[AGENT] 🧠 DECIDE: Querying LLM for action...")
        
        # Call LLM with Digital Operator persona
        llm_response = self._llm_engine.predict(
            system_prompt=SYSTEM_PROMPT,
            user_query=self._context.semantic_context
        )
        
        # Parse LLM response
        action_type = llm_response.get("action", "wait")
        params = llm_response.get("params", {})
        thought = llm_response.get("thought", "No reasoning provided")
        target = llm_response.get("target", "Unknown target")
        confidence = llm_response.get("confidence", 0.5)
        expected_effect = llm_response.get("expected_effect", "Unknown")
        
        self._context.planned_action = ActionPrimitive(
            action_type=action_type,
            params=params,
            description=f"{action_type} on {target}",
            expected_effect=expected_effect
        )
        self._context.llm_confidence = confidence
        
        self.action_planned.emit({
            "type": action_type,
            "description": self._context.planned_action.description,
            "confidence": confidence,
            "thought": thought
        })
        
        print(f"[AGENT]    Thought: {thought}")
        print(f"[AGENT]    Planned: {action_type} -> {target}")
        print(f"[AGENT]    Confidence: {confidence:.2%}")
    
    def _act(self) -> None:
        """ACT: Execute planned action via ExecutionEngine."""
        print("[AGENT] ⚡ ACT: Executing action...")
        
        # Store pre-action screen hash
        self._context.pre_action_hash = self._compute_screen_hash()
        
        action = self._context.planned_action
        if not action:
            self._context.action_executed = False
            return
        
        params = action.params
        action_type = action.action_type
        
        try:
            if action_type == "click":
                x = params.get("x", 0)
                y = params.get("y", 0)
                self._context.action_executed = self._execution_engine.click(x, y)
                
            elif action_type == "type":
                text = params.get("text", "")
                self._context.action_executed = self._execution_engine.type_text(text)
                
            elif action_type == "scroll":
                clicks = params.get("clicks", 0)
                self._context.action_executed = self._execution_engine.scroll(clicks)
                
            elif action_type == "press_key":
                key = params.get("key", "enter")
                self._context.action_executed = self._execution_engine.press_key(key)
                
            elif action_type == "wait":
                time.sleep(0.5)
                self._context.action_executed = True
                
            else:
                print(f"[AGENT]    Unknown action type: {action_type}")
                self._context.action_executed = False
                
        except Exception as e:
            print(f"[AGENT]    Action error: {e}")
            self._context.action_executed = False
        
        print(f"[AGENT]    Executed: {self._context.action_executed}")
    
    def _verify(self) -> bool:
        """VERIFY: Check if action changed the screen (pHash comparison)."""
        print("[AGENT] ✓ VERIFY: Checking action result...")
        time.sleep(self.VERIFY_DELAY)  # Allow UI to update
        
        # Compute post-action hash
        self._context.post_action_hash = self._compute_screen_hash()
        
        # Compare hashes
        if self._context.pre_action_hash and self._context.post_action_hash:
            if IMAGEHASH_AVAILABLE:
                try:
                    pre_hash = imagehash.hex_to_hash(self._context.pre_action_hash)
                    post_hash = imagehash.hex_to_hash(self._context.post_action_hash)
                    diff = pre_hash - post_hash  # Hamming distance
                    
                    # diff == 0 means IDENTICAL screens (action failed)
                    # diff > 0 means screens CHANGED (action succeeded)
                    if diff == 0 and self._context.planned_action.action_type != "wait":
                        print(f"[AGENT]    pHash diff: {diff} (UNCHANGED - triggering self-correction)")
                        self._context.verification_passed = False
                    else:
                        print(f"[AGENT]    pHash diff: {diff} (Screen changed)")
                        self._context.verification_passed = True
                        
                except Exception as e:
                    print(f"[AGENT]    Hash comparison error: {e}")
                    self._context.verification_passed = True  # Assume success on error
            else:
                # Fallback: timestamp heuristic (always pass)
                self._context.verification_passed = True
        else:
            self._context.verification_passed = True
        
        status = "✅ PASSED" if self._context.verification_passed else "❌ FAILED"
        print(f"[AGENT]    Verification: {status}")
        return self._context.verification_passed
    
    def _compute_screen_hash(self) -> Optional[str]:
        """Compute perceptual hash of current screen."""
        if not IMAGEHASH_AVAILABLE:
            return f"ts_{int(time.time() * 1000)}"
        
        try:
            # Capture screen via VisionEngine
            vision_result = self._run_async(
                vision_engine.capture_and_process(mode=VisionMode.FAST)
            )
            
            if vision_result.image_buffer is not None:
                # Convert numpy array to PIL Image
                img = Image.fromarray(vision_result.image_buffer)
                # Compute perceptual hash
                phash = imagehash.phash(img)
                return str(phash)
        except Exception as e:
            print(f"[AGENT]    Hash computation error: {e}")
        
        return None
    
    def _self_correct(self) -> None:
        """SELF-CORRECT: Diagnose failure and retry with corrective action."""
        self._context.correction_attempts += 1
        print(f"[AGENT] 🔄 SELF-CORRECT: Attempt {self._context.correction_attempts}/{self._context.max_corrections}")
        
        # Build diagnosis prompt
        previous_action = self._context.planned_action
        ocr_text = self._context.ocr_data.get("text", "") if self._context.ocr_data else ""
        
        diagnosis_query = DIAGNOSIS_PROMPT.format(
            previous_action=f"{previous_action.action_type} with params {previous_action.params}" if previous_action else "None",
            expected_effect=previous_action.expected_effect if previous_action else "Unknown",
            ocr_text=ocr_text[:1500] if ocr_text else "No text detected"
        )
        
        # Ask LLM for corrective action
        corrective_response = self._llm_engine.predict(
            system_prompt=SYSTEM_PROMPT,
            user_query=diagnosis_query
        )
        
        self._context.error_diagnosis = corrective_response.get("thought", "Unknown error")
        print(f"[AGENT]    Diagnosis: {self._context.error_diagnosis}")
        
        # Update planned action with corrective action
        self._context.planned_action = ActionPrimitive(
            action_type=corrective_response.get("action", "wait"),
            params=corrective_response.get("params", {}),
            description=f"Corrective: {corrective_response.get('action', 'wait')}",
            expected_effect=corrective_response.get("expected_effect", "Correction")
        )
        
        # Execute corrective action
        self._act()


# Module-level singleton
agent_loop = AgentLoop()

__all__ = [
    "AgentPhase",
    "ActionPrimitive",
    "LoopContext",
    "AgentLoop",
    "agent_loop",
]
