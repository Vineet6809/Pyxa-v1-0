"""
Local LLM Engine for PyXA (The Brain).
Wraps llama-cpp-python for GGUF inference.
"""
import os
import json
import logging
from typing import Dict, Any, Optional

# Configure logging
logger = logging.getLogger("PyXA.Brain")

# Optional import for graceful degradation
try:
    from llama_cpp import Llama
    LLAMA_AVAILABLE = True
except ImportError:
    LLAMA_AVAILABLE = False
    logger.warning("llama-cpp-python not installed. Local Brain will run in MOCK mode.")

class LlmEngine:
    """
    Manages the local Large Language Model (Qwen 2.5 3B).
    """
    def __init__(self, model_path: Optional[str] = None):
        self.output_format = "json"  # Enforce JSON output
        self.model = None
        self._mock_mode = False

        if not LLAMA_AVAILABLE:
            self._mock_mode = True
            return

        # Default path relative to this file: ../../assets/models/
        if model_path is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            model_path = os.path.join(base_dir, "assets", "models", "Qwen2.5-3B-Instruct-Q4_K_M.gguf")

        if not os.path.exists(model_path):
            logger.error(f"Model file not found at: {model_path}")
            logger.warning("Switching to MOCK mode.")
            self._mock_mode = True
            return

        try:
            # Initialize Llama (CPU-optimized by default in wheels)
            # n_ctx=4096 is decent for Qwen
            # n_gpu_layers=0 (CPU) or -1 (All GPU if supported)
            logger.info(f"Loading Local Brain from: {model_path}")
            self.model = Llama(
                model_path=model_path,
                n_ctx=4096,
                n_gpu_layers=0,  # Explicitly CPU for i5-1235U stability
                verbose=False
            )
            logger.info("Local Brain initialized successfully.")
        except Exception as e:
            logger.error(f"Failed to initialize Llama: {e}")
            self._mock_mode = True

    def predict(self, system_prompt: str, user_query: str) -> Dict[str, Any]:
        """
        Generate a JSON response from the LLM.
        """
        if self._mock_mode:
            return self._mock_response(user_query)

        # Qwen-Instruct template
        # <|im_start|>system\n{sys}<|im_end|>\n<|im_start|>user\n{user}<|im_end|>\n<|im_start|>assistant\n
        
        full_prompt = (
            f"<|im_start|>system\n{system_prompt}\n"
            f"You must respond with valid JSON only.\n<|im_end|>\n"
            f"<|im_start|>user\n{user_query}<|im_end|>\n"
            f"<|im_start|>assistant\n"
        )

        try:
            output = self.model(
                full_prompt,
                max_tokens=512,
                stop=["<|im_end|>"],
                echo=False,
                temperature=0.1  # Low temp for deterministic actions
            )
            
            # Extract text
            response_text = output['choices'][0]['text'].strip()
            
            # Identify JSON block if markdown fences used
            if "```json" in response_text:
                start = response_text.find("```json") + 7
                end = response_text.rfind("```")
                response_text = response_text[start:end].strip()
            elif "```" in response_text:
                start = response_text.find("```") + 3
                end = response_text.rfind("```")
                response_text = response_text[start:end].strip()

            # Parse JSON
            try:
                return json.loads(response_text)
            except json.JSONDecodeError:
                logger.error(f"LLM produced invalid JSON: {response_text}")
                return {"error": "Invalid JSON output", "raw": response_text}

        except Exception as e:
            logger.error(f"Inference failed: {e}")
            return {"error": f"Inference failed: {str(e)}"}

    def _mock_response(self, query: str) -> Dict[str, Any]:
        """Fallback response for testing without model."""
        logger.info(f"[MOCK] Processing query: {query}")
        return {
            "thought": "I am in MOCK mode. Returning placeholder action.",
            "action": "wait",
            "params": {},
            "confidence": 1.0
        }
