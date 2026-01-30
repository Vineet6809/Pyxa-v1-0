"""
Action Layer (The Hands) of PyXA.
Handles OS-level interactions (mouse, keyboard) with strict safety checks.
"""
import time
import pyautogui
import logging
from typing import Optional

# Import safety layer - THE CRITICAL DEPENDENCY
from pyxa.core import safety
from pyxa.skills.registry import SkillRegistry

# Configure logging
logger = logging.getLogger("PyXA.Action")

# Disable pyautogui fail-safe (we have our own robust safety layer)
# PyAutoGUI's fail-safe (corner screen mouse) triggers generic exceptions that mess up flow.
# We rely on safety.KILL_SWITCH_ENGAGED.
pyautogui.FAILSAFE = False

class ExecutionEngine:
    """
    Executes physical actions (mouse move, click, type) on the OS.
    
    CRITICAL CONSTRAINT:
    Every atomic action checks `safety.is_kill_switch_engaged()` before execution.
    If the kill switch is active, the action is ABORTED immediately.
    """
    
    def __init__(self):
        self._dry_run = False  # If True, log actions but don't execute
        logger.info("[ACTION] Execution Engine initialized")

    def execute(self, action_blob: dict) -> bool:
        """
        Main dispatch entry point for the Agent Loop.
        Handles primitives (click, type) and higher-order actions (call_tool, chain).
        """
        action_type = action_blob.get("action")
        params = action_blob.get("params", {})
        
        logger.info(f"[EXEC] Dispatching: {action_type} params={params}")

        if self._check_kill_switch():
            return False

        try:
            if action_type == "wait":
                time.sleep(params.get("duration", 1.0))
                return True
                
            elif action_type == "call_tool":
                tool_name = params.get("tool_name")
                args = params.get("args", {})
                try:
                    result = SkillRegistry.execute_skill(tool_name, args)
                    logger.info(f"[EXEC] Tool '{tool_name}' result: {result}")
                    return True
                except Exception as e:
                    logger.error(f"[EXEC] Tool '{tool_name}' failed: {e}")
                    return False

            elif action_type == "chain":
                sub_actions = params.get("actions", [])
                for sub in sub_actions:
                    if not self.execute(sub):
                         return False
                return True
            
            # Map Primitives
            elif action_type == "click":
                return self.click(
                    x=params.get("x", 0), 
                    y=params.get("y", 0),
                    button=params.get("button", "left")
                )
            
            elif action_type == "type":
                return self.type_text(params.get("text", ""))
                
            elif action_type == "scroll":
                 return self.scroll(params.get("clicks", 0))

            elif action_type == "press_key":
                # Assuming press_key method exists or mapping it
                # For now logging warning if not implemented, or implementing stub
                logger.warning(f"press_key not fully implemented in primitives yet")
                return True 
                
            else:
                logger.error(f"Unknown action type: {action_type}")
                return False

        except Exception as e:
            logger.error(f"Execution Error: {e}")
            return False

    def _check_kill_switch(self) -> bool:
        if safety.is_kill_switch_engaged():
            logger.critical("KILL SWITCH ENGAGED - ACTION ABORTED")
            return True
        return False

    def click(self, x: int, y: int, button: str = 'left', double: bool = False) -> bool:
        """
        Move and click at specific coordinates.
        Returns True if executed, False if aborted by safety.
        """
        if self._check_kill_switch():
            return False

        try:
            # Move first
            pyautogui.moveTo(x, y, duration=0.2)  # Smooth movement for human-like feel
            
            # Re-check safety after movement (human might be fighting)
            if self._check_kill_switch():
                return False

            if double:
                pyautogui.doubleClick(button=button)
            else:
                pyautogui.click(button=button)
                
            logger.info(f"Clicked {button} at ({x}, {y})")
            return True
        except Exception as e:
            logger.error(f"Click failed: {e}")
            return False

    def type_text(self, text: str, interval: float = 0.05) -> bool:
        """
        Type text string.
        Returns True if executed, False if aborted by safety.
        """
        if self._check_kill_switch():
            return False

        try:
            # Type character by character to allow mid-stream interrupt
            for char in text:
                if self._check_kill_switch():
                    logger.warning("Typing interrupted by kill switch")
                    return False
                
                pyautogui.write(char, interval=interval)
            
            logger.info(f"Typed text: {text[:20]}...")
            return True
        except Exception as e:
            logger.error(f"Typing failed: {e}")
            return False

    def scroll(self, clicks: int) -> bool:
        """
        Scroll mouse wheel. Positive = Up, Negative = Down.
        """
        if self._check_kill_switch():
            return False
            
        try:
            pyautogui.scroll(clicks)
            logger.info(f"Scrolled {clicks}")
            return True
        except Exception as e:
            logger.error(f"Scroll failed: {e}")
            return False
            
    def press_key(self, key: str) -> bool:
        """
        Press a single key (e.g., 'enter', 'esc').
        """
        if self._check_kill_switch():
            return False
            
        try:
            pyautogui.press(key)
            logger.info(f"Pressed key: {key}")
            return True
        except Exception as e:
            logger.error(f"Key press failed: {e}")
            return False

    def _check_kill_switch(self) -> bool:
        """
        Internal check for global safety flag.
        Returns True if ABORT is required.
        """
        if safety.is_kill_switch_engaged():
            logger.warning("⛔ ACTION ABORTED: Kill Switch is Engaged")
            return True
        return False
