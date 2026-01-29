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
