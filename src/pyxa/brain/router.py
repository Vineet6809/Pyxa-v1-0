from pyxa.brain.providers import GeminiProvider, KimiProvider
from pyxa.brain.manager import ContextManager
import os
import logging

logger = logging.getLogger("PyXA.Brain.Router")

class BrainRouter:
    """
    The Switchboard.
    Decides whether to use the Fast Brain (Gemini) or Deep Brain (Kimi).
    CONFIGURATION: GEMINI PRIORITY (Cost/Speed Optimization)
    """
    def __init__(self):
        # Initialize providers
        self.gemini = GeminiProvider()
        self.kimi = KimiProvider()
        self.context_manager = ContextManager()

    def predict(self, system_prompt: str, history: list, task_type: str = "GENERAL") -> str:
        """
        Routes the request.
        STRATEGY: ALWAYS try Gemini (1.5 Flash) first. Only use Kimi if Gemini fails.
        """
        
        # 1. Sanitize Context
        clean_history = self.context_manager.prune(history, keep_last=30)
        
        # 2. Execution Strategy: Primary -> Fallback
        
        # --- PRIMARY: GEMINI ---
        try:
            # logger.info(f"🧠 Router: Using Primary (Gemini 1.5 Flash). Task: {task_type}")
            response = self.gemini.predict(system_prompt, clean_history)
            
            # Simple check for empty/error response from provider wrapper
            if not response or '{"error"' in response:
                 # If Gemini wrapper returned an explicit error JSON string
                 raise Exception(f"Gemini returned error: {response}")
                 
            return response
            
        except Exception as e:
            logger.warning(f"⚠️ Primary (Gemini) Failed: {e}")
            
            # --- FALLBACK: KIMI ---
            logger.info("🔄 Switching to Fallback (Kimi/HF)...")
            try:
                return self.kimi.predict(system_prompt, clean_history)
            except Exception as e2:
                logger.error(f"❌ Fallback (Kimi) Failed: {e2}")
                return '{"error": "All brains failed.", "thought": "Both Gemini and Kimi are down."}'

# Singleton instance
brain = BrainRouter()
