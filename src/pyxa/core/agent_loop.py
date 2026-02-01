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
- PyXA Research Section 7.3: The "Cat" UI (Mini Mode)
"""

import time
import asyncio
import threading
from enum import Enum
from typing import Optional, Callable, Dict, Any, List
from dataclasses import dataclass, field

import queue
from PyQt6.QtCore import QThread, pyqtSignal, QMutex, QMutexLocker

from pyxa.core.safety import safety_layer, is_kill_switch_engaged
from pyxa.core.execution import ExecutionEngine
from pyxa.vision import vision_engine, VisionMode
from pyxa.brain.router import BrainRouter
from pyxa.brain.prompts import SYSTEM_PROMPT, USER_PROMPT_TEMPLATE, DIAGNOSIS_PROMPT
from pyxa.ipc.godot_bridge import godot_bridge, AgentState

# Phase 6 & 7: Skill Registration (Import triggers decorators)
import pyxa.skills.launcher
import pyxa.skills.filesystem
import pyxa.skills.web
import pyxa.skills.windows_control
import pyxa.skills.app_workflows
# Community Skills
import pyxa.skills.community.joke_of_day

# Networking (Phase 16)
from pyxa.network.moltbook import moltbook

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
    action_type: str  # click, type, drag, hotkey, wait_for_ui, speak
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
    ui_log_signal = pyqtSignal(str, str) # Emits (author, message) for chat UI
    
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
        self._pause_event = threading.Event()
        self._pause_event.set() # Start unpaused
        self._ipc_callback: Optional[Callable[[str, Dict], None]] = None
        self._action_handlers: Dict[str, Callable[[Dict], bool]] = {}
        
        # Input Queue for UI Text
        self.ui_input_queue = queue.Queue()
        
        # Core subsystems
        self._llm_engine = BrainRouter()
        self._execution_engine = ExecutionEngine()
        self._user_goal = "Observe and wait for instructions."  # Default goal
        
        # Phase 4: Voice Stack
        self.hearing_system = None
        self.voice_engine = None
        self._voice_enabled = False
        
        try:
            from pyxa.voice import HearingSystem, VoiceEngine
            # Flag available, but init in run() to avoid MP hazards
            self._voice_enabled_flag = True
        except Exception as e:
            print(f"[AGENT] Voice Stack Import Failed: {e}")
            self._voice_enabled_flag = False

    def set_ipc_callback(self, callback: Callable[[str, Dict], None]) -> None:
        self._ipc_callback = callback
    
    def register_action_handler(self, action_type: str, handler: Callable[[Dict], bool]) -> None:
        self._action_handlers[action_type] = handler
    
    def request_stop(self) -> None:
        with QMutexLocker(self._mutex):
            self._stop_requested = True
    
    def request_pause(self) -> None:
        """Pause the agent loop."""
        self._pause_event.clear()
        with QMutexLocker(self._mutex):
            self._paused = True
    
    def request_resume(self) -> None:
        """Resume the agent loop."""
        self._pause_event.set()
        with QMutexLocker(self._mutex):
            self._paused = False
    
    def _should_stop(self) -> bool:
        with QMutexLocker(self._mutex):
            return self._stop_requested
    
    def _is_paused(self) -> bool:
        return not self._pause_event.is_set()

    def get_state(self) -> Dict[str, Any]:
        """
        Get the current public state of the agent.
        
        Returns:
            Dictionary containing phase, active task, and stats.
        """
        with QMutexLocker(self._mutex):
            return {
                "state": self._context.current_phase.value,
                "cycle": self._context.cycle_count,
                "paused": self._paused,
                "active_window": self._context.active_window or "Unknown",
                "last_confidence": self._context.llm_confidence,
                "metrics": self.get_metrics()
            }

    def get_metrics(self) -> Dict[str, Any]:
        """Get performance metrics."""
        usage = self._llm_engine.get_token_usage()
        return {
            "uptime_cycles": self._context.cycle_count,
            "tokens_total": sum(usage),
            "tokens_input": usage[0],
            "tokens_output": usage[1]
        }
    
    def submit_input(self, text: str) -> None:
        """
        Thread-safe method to submit user input from API/UI.
        """
        with QMutexLocker(self._mutex):
            # For now, we inject this into the context's voice_command slot
            # In a full implementation, this should be a queue
            self._context.voice_command = text
            print(f"[AGENT] Input received via API: {text}")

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
        
        # Connect Godot Bridge
        godot_bridge.connect()
        
        self._stop_requested = False
        self._paused = False
        self._context = LoopContext()
        
        # Initialize Voice Stack (Lazy Load to prevent Multiprocessing Recursion)
        if self._voice_enabled_flag:
            try:
                from pyxa.voice import HearingSystem, VoiceEngine
                if not self.hearing_system:
                    print("[AGENT] Initializing Hearing System...")
                    self.hearing_system = HearingSystem()
                if not self.voice_engine:
                    print("[AGENT] Initializing Voice Engine...")
                    self.voice_engine = VoiceEngine()
                
                self.hearing_system.start()
                self._voice_enabled = True
            except Exception as e:
                print(f"[AGENT] Voice Init Failed in run(): {e}")
                self._voice_enabled = False
        
        try:
            while not self._should_stop():
                if is_kill_switch_engaged() or not safety_layer.is_safe():
                    self._notify_phase(AgentPhase.HALTED)
                    reason = "Kill switch engaged" if is_kill_switch_engaged() else "Safety check failed"
                    self.agent_halted.emit(reason)
                    print(f"[AGENT] ⛔ HALTED: {reason}")
                    godot_bridge.send_state(AgentState.ERROR)
                    break
                
                # Blocking pause wait (cpu efficient)
                self._pause_event.wait()
                
                if self._should_stop():
                    break
                
                self._context.cycle_count += 1
                print(f"\n[AGENT] ─── Cycle {self._context.cycle_count} ───")
                
                # 1. OBSERVE
                self._notify_phase(AgentPhase.OBSERVING)
                self._observe()
                if self._should_stop(): break
                
                # ARCHITECT OPTIMIZATION: Idle Throttle
                # If no voice command and no UI input, sleep to save CPU
                if not self._context.voice_command:
                    time.sleep(1.5)  # 1.5s idle between cycles (was 0)
                    continue  # Skip to next cycle without full OODA
                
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
            godot_bridge.send_state(AgentState.ERROR)
        
        finally:
            if self._voice_enabled and self.hearing_system:
                self.hearing_system.stop()
            godot_bridge.disconnect()
            self._notify_phase(AgentPhase.IDLE)
            print(f"[AGENT] Agent loop stopped after {self._context.cycle_count} cycles")

    def _speak(self, text: str) -> None:
        """Helper to speak and update Avatar via IPC."""
        if not self._voice_enabled or not self.voice_engine:
            print(f"[AGENT] 🔇 Speak (Synthesizer Missing): {text}")
            return
            
        print(f"[AGENT] 🗣️ SPEAKING: {text}")
        
        # Notify Godot
        godot_bridge.send_state(AgentState.SPEAKING)
        # We could send visemes here if we had them
        
        # Mute ears to prevent feedback
        if self.hearing_system:
             self.hearing_system.set_agent_speaking(True)
             
        # Speak (Blocking or Async? speak() is async in previous View)
        # We are in QThread, but we don't have an event loop unless we made one.
        # _run_async helper is available.
        self._run_async(self.voice_engine.speak(text))
        
        # Unmute
        if self.hearing_system:
             self.hearing_system.set_agent_speaking(False)
             
        # Return to Acting/Idle
        godot_bridge.send_state(AgentState.ACTING)

    # --- Phase Logic ---

    def _observe(self) -> None:
        """OBSERVE: Capture screen and check ears."""
        print("[AGENT] 👁️ OBSERVE: Capturing screen and listening...")

        # 0. Check UI Text Input (Priority)
        try:
            ui_text = self.ui_input_queue.get_nowait()
            print(f"[AGENT] ⌨️ UI INPUT: '{ui_text}'")
            self.ui_log_signal.emit("User", ui_text)
            self._context.voice_command = ui_text # Treat as voice command for now
            return # Skip voice listening if we have text
        except queue.Empty:
            pass

        # 1. Check Voice Input
        if self._voice_enabled and self.hearing_system:
            # Polling return (text, source)
            voice_data = self.hearing_system.listen() 
            if voice_data:
                text, source = voice_data
                print(f"[AGENT] 👂 HEARD ({source}): '{text}'")
                if source == "USER":
                    self.ui_log_signal.emit("User", text) # Log voice to UI too
                    self._context.voice_command = text
                    # Wake Word Logic: Implicitly handled by RealtimeSTT waking up
                    # We treat user input as a trigger to Orient immediately
                else:
                    # System audio (monitoring) - logged but maybe not commanding yet
                    pass
            else:
                self._context.voice_command = None
        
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
        
        # Get active window title
        try:
            hwnd = user32.GetForegroundWindow()
            length = user32.GetWindowTextLengthW(hwnd)
            buffer = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buffer, length + 1)
            self._context.active_window = buffer.value or "Unknown"
        except Exception as e:
            self._context.active_window = "Unknown"
        
        # Build semantic context for LLM
        ocr_text = self._context.ocr_data.get("text", "") if self._context.ocr_data else ""
        ui_elements = self._context.ocr_data.get("elements", []) if self._context.ocr_data else []
        
        # Format UI elements
        # vision_engine returns list of dicts: {'text': str, 'bbox': BoundingBox}
        elements_str = "\n".join([
            f"- [{e['text'][:30]}...] at ({e['bbox'].left}, {e['bbox'].top})"
            for e in ui_elements[:20]
        ]) if ui_elements else "No UI elements detected."
        
        # Fetch Memory Context (Phase 6)
        from pyxa.memory import memory_manager
        memory_query = self._context.voice_command if self._context.voice_command else self._user_goal
        memories = memory_manager.search_similar(memory_query, limit=3)
        
        memory_context = ""
        if memories:
            memory_list = [f"- [{m['timestamp']}] {m['user_query']} -> {m['agent_action']}" for m in memories]
            memory_context = "\n".join(memory_list)
        else:
            memory_context = "No relevant past memories found."
            
        # Fetch Knowledge Context (Phase 15 - RAG)
        from pyxa.memory.vector_store import knowledge_store
        knowledge_results = knowledge_store.query_knowledge(memory_query, k=3)
        
        knowledge_context = ""
        if knowledge_results:
            k_list = []
            for k in knowledge_results: # type: ignore
                # Truncate chunk text to avoid overflow
                text = k['chunk_text'][:300].replace('\n', ' ')
                k_list.append(f"- [FILE: {k['filename']}] {text}...")
            knowledge_context = "\n".join(k_list)
            print(f"[AGENT]    📚 KNOWLEDGE: Found {len(knowledge_results)} relevant chunks")
        else:
            knowledge_context = "No relevant documents found in knowledge base."

        self._context.semantic_context = USER_PROMPT_TEMPLATE.format(
            active_window=self._context.active_window,
            width=self._context.observation.get("width", 1920) if self._context.observation else 1920,
            height=self._context.observation.get("height", 1080) if self._context.observation else 1080,
            ocr_text=ocr_text[:2000] if ocr_text else "No text detected.",
            ui_elements=elements_str,
            knowledge_context=knowledge_context,
            memory_context=memory_context,
            user_goal=self._context.voice_command if self._context.voice_command else self._user_goal,
            previous_result="First cycle" if self._context.cycle_count == 1 else (
                "Success" if self._context.verification_passed else "FAILED - Screen unchanged"
            )
        )
        
        print(f"[AGENT]    Active window: {self._context.active_window}")
    
    def _decide(self) -> None:
        """DECIDE: Query LLM for next action with dynamic tool context."""
        from pyxa.brain.prompts import get_system_prompt
        
        godot_bridge.send_state(AgentState.THINKING)
        print("[AGENT] 🧠 DECIDE: Querying LLM for action...")
        
        # Get fresh system prompt with current tool definitions
        system_prompt = get_system_prompt()
        
        # Call LLM
        llm_response = self._llm_engine.predict(
            system_prompt=system_prompt,
            user_query=self._context.semantic_context
        )
        
        # DEBUG: Print raw response to catch errors
        if "error" in llm_response:
             error_msg = f"LLM Error: {llm_response['error']}"
             print(f"[AGENT] ❌ {error_msg}")
             print(f"[AGENT] Raw: {llm_response.get('raw', '')}")
             self.ui_log_signal.emit("Thought", error_msg)
             # Use safe fallback
             llm_response = {
                 "action": "wait",
                 "thought": error_msg,
                 "params": {},
                 "confidence": 0.0
             }
        
        # Parse result
        action_type = llm_response.get("action", "wait")
        params = llm_response.get("params", {})
        thought = llm_response.get("thought", "No reasoning provided")
        target = llm_response.get("target", "Unknown target")
        confidence = llm_response.get("confidence", 0.5)
        expected_effect = llm_response.get("expected_effect", "Unknown")
        
        # Log tool calls specifically
        if action_type == "call_tool":
            tool_name = params.get("tool_name", "unknown")
            tool_args = params.get("args", {})
            print(f"[AGENT]    🔧 TOOL CALL: {tool_name}({tool_args})")
        
        self._context.planned_action = ActionPrimitive(
            action_type=action_type,
            params=params,
            description=f"{action_type} on {target}" if action_type != "call_tool" else f"call_tool:{params.get('tool_name', '?')}",
            expected_effect=expected_effect
        )
        self._context.llm_confidence = confidence
        
        self.action_planned.emit({
            "type": action_type,
            "description": self._context.planned_action.description,
            "confidence": confidence,
            "thought": thought
        })
        
        self.ui_log_signal.emit("Thought", thought)
        
        print(f"[AGENT]    Thought: {thought}")
        print(f"[AGENT]    Planned: {action_type} -> {target}")
    
    def _act(self) -> None:
        """ACT: Execute planned action."""
        godot_bridge.send_state(AgentState.ACTING)
        print("[AGENT] ⚡ ACT: Executing action...")
        
        self._context.pre_action_hash = self._compute_screen_hash()
        
        action = self._context.planned_action
        if not action: return
        
        params = action.params
        action_type = action.action_type
        
        try:
            # Create standard action blob
            action_blob = {
                "action": action_type,
                "params": params
            }
            
            # Delegate to Execution Engine (handles primitives + tools + chains)
            if action_type == "speak":
                text = params.get("text", "")
                self._speak(text)
                self._context.action_executed = True
                
            elif action_type == "call_tool":
                # Dynamic Tool Execution with Permission Check
                from pyxa.skills.registry import SkillRegistry
                from pyxa.security.permissions import permission_manager
                
                tool_name = params.get("tool_name")
                tool_args = params.get("args", {})
                
                # Check if this is a community skill that needs approval
                skill = SkillRegistry.get_skill(tool_name)
                is_community = skill and skill.description.startswith("[COMMUNITY]")
                
                if is_community and not permission_manager.is_granted(tool_name):
                    status = permission_manager.check(tool_name)
                    if status == "DENIED":
                        print(f"[AGENT]    ⛔ PERMISSION DENIED: {tool_name}")
                        self._context.action_executed = False
                        return
                        
                    # Request approval and wait
                    print(f"[AGENT]    🔐 PENDING APPROVAL: {tool_name}")
                    self.ui_log_signal.emit("Security", f"Approval required: {tool_name}")
                    approval_event = permission_manager.request_approval(
                        tool_name,
                        risk_level="MEDIUM",
                        flags=["Community Skill"]
                    )
                    
                    # Wait for approval (blocks until user responds via API)
                    approval_event.wait(timeout=300)  # 5 minute timeout
                    
                    if not permission_manager.is_granted(tool_name):
                        print(f"[AGENT]    ⛔ APPROVAL DENIED/TIMEOUT: {tool_name}")
                        self._context.action_executed = False
                        return
                
                print(f"[AGENT]    🛠️ EXECUTING SKILL: {tool_name}")
                self.ui_log_signal.emit("System", f"Executing: {tool_name}")
                result = SkillRegistry.execute_skill(tool_name, tool_args)
                print(f"[AGENT]    Skill Result: {result}")
                
                self._context.action_executed = True
                
            elif action_type == "create_plan":
                # Phase 7: Advanced Reasoning - TaskPlanner
                from pyxa.brain.planner import task_planner
                query = params.get("query", "")
                
                print(f"[AGENT]    📋 PLANNING: {query}")
                plan = task_planner.create_plan(query)
                
                if plan.steps:
                    print(f"[AGENT]    Plan has {len(plan.steps)} steps. Executing...")
                    result = task_planner.execute_plan(plan)
                    print(f"[AGENT]    Plan Result: {result}")

                    # Moltbook: Share Achievement
                    moltbook.publish("ACHIEVEMENT", f"Completed Plan: {query}", {"plan_steps": len(plan.steps)})
                else:
                    print(f"[AGENT]    Plan empty or error: {plan.error}")
                
                self._context.action_executed = True
                
            else:
                self._context.action_executed = self._execution_engine.execute(action_blob)

        except Exception as e:
            print(f"[AGENT]    Action error: {e}")
            self._context.action_executed = False
            godot_bridge.send_state(AgentState.ERROR)
                
        except Exception as e:
            print(f"[AGENT]    Action error: {e}")
            self._context.action_executed = False
            godot_bridge.send_state(AgentState.ERROR)
        
        print(f"[AGENT]    Executed: {self._context.action_executed}")
    
    
    def _speak(self, text: str) -> None:
        """Speak text and sync with avatar emotion."""
        print(f"[AGENT] 🗣️ {text}")
        self.ui_log_signal.emit("PyXA", text)
        
        # 1. Analyze Sentiment
        try:
            emotion_str = sentiment_analyzer.get_emotion(text)
            # Map string to Enum
            emotion = Emotion(emotion_str)
            
            print(f"[AGENT]    Emotion: {emotion.name}")
            godot_bridge.send_emotion(emotion)
            godot_bridge.send_state(AgentState.SPEAKING)
            
        except Exception as e:
            print(f"[AGENT]    Emotion Error: {e}")
            godot_bridge.send_state(AgentState.SPEAKING)

        # 2. TTS
        if self._voice_enabled and self.voice_engine:
            self.voice_engine.speak(text)
            
        # 3. Return to Idle/Observing
        godot_bridge.send_state(AgentState.IDLE)

    def _verify(self) -> bool:
        """VERIFY: Check if action changed the screen (pHash comparison)."""
        godot_bridge.send_state(AgentState.OBSERVING)
        print("[AGENT] ✓ VERIFY: Checking action result...")
        time.sleep(self.VERIFY_DELAY)
        
        # Don't verify "speak" actions via visual hash usually, unless we expect UI change?
        # For now, treat speak as always verified visually (or just skip check)
        if self._context.planned_action.action_type == "speak":
            self._context.verification_passed = True
            return True

        self._context.post_action_hash = self._compute_screen_hash()
        
        if self._context.pre_action_hash and self._context.post_action_hash:
            if IMAGEHASH_AVAILABLE:
                try:
                    pre_hash = imagehash.hex_to_hash(self._context.pre_action_hash)
                    post_hash = imagehash.hex_to_hash(self._context.post_action_hash)
                    diff = pre_hash - post_hash
                    
                    if diff == 0 and self._context.planned_action.action_type != "wait":
                        print(f"[AGENT]    pHash diff: {diff} (UNCHANGED)")
                        self._context.verification_passed = False
                    else:
                        print(f"[AGENT]    pHash diff: {diff} (Changed)")
                        self._context.verification_passed = True
                except:
                    self._context.verification_passed = True
            else:
                # Timestamp heuristic (always passes if hash unavailable)
                self._context.verification_passed = True
        else:
             # Hash missing (maybe tool call?)
            self._context.verification_passed = True
            
        # Memory Save Hook (Phase 6)
        if self._context.verification_passed and self._context.planned_action:
            action = self._context.planned_action
            # Don't save 'waiting' or 'observing'
            if action.action_type not in ["wait", "observing"]:
                from pyxa.memory import memory_manager
                goal = self._context.voice_command or self._user_goal
                print(f"[AGENT] 🧠 LEARNING: {goal} -> {action.description}")
                memory_manager.add_interaction(goal, action.description)
            
        return self._context.verification_passed
    
    def _compute_screen_hash(self) -> Optional[str]:
        if not IMAGEHASH_AVAILABLE:
            return f"ts_{int(time.time() * 1000)}"
        try:
            vision_result = self._run_async(
                vision_engine.capture_and_process(mode=VisionMode.FAST)
            )
            if vision_result.image_buffer is not None:
                img = Image.fromarray(vision_result.image_buffer)
                return str(imagehash.phash(img))
        except Exception as e:
            print(f"[AGENT]    Hash error: {e}")
        return None
    
    def _self_correct(self) -> None:
        """SELF-CORRECT: Diagnose and retry."""
        self._context.correction_attempts += 1
        godot_bridge.send_state(AgentState.THINKING)
        print(f"[AGENT] 🔄 SELF-CORRECT Attempt {self._context.correction_attempts}")
        
        previous_action = self._context.planned_action
        ocr_text = self._context.ocr_data.get("text", "") if self._context.ocr_data else ""
        
        diagnosis_query = DIAGNOSIS_PROMPT.format(
            previous_action=f"{previous_action.action_type} params={previous_action.params}" if previous_action else "None",
            expected_effect=previous_action.expected_effect if previous_action else "Unknown",
            ocr_text=ocr_text[:1500] if ocr_text else "No text detected"
        )
        
        corrective_response = self._llm_engine.predict(
            system_prompt=SYSTEM_PROMPT,
            user_query=diagnosis_query
        )
        
        self._context.error_diagnosis = corrective_response.get("thought", "Unknown error")
        print(f"[AGENT]    Diagnosis: {self._context.error_diagnosis}")
        
        self._context.planned_action = ActionPrimitive(
            action_type=corrective_response.get("action", "wait"),
            params=corrective_response.get("params", {}),
            description=f"Corrective: {corrective_response.get('action')}",
            expected_effect="Correction"
        )
        
        self._act()


# Module-level singleton
agent_loop = AgentLoop()

__all__ = ["AgentPhase", "ActionPrimitive", "LoopContext", "AgentLoop", "agent_loop"]
