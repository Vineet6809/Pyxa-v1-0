"""
PyXA Brain Engine - Hybrid Local/Cloud LLM Support.

Architecture:
- LocalBrain: Llama.cpp (GGUF) for offline inference
- CloudBrain: OpenAI-compatible API (DeepSeek/Gemini/OpenAI/Groq)
- HybridBrain: Primary + Fallback logic with automatic switching
"""
import os
import json
import logging
import threading
import time
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, Tuple
from dataclasses import dataclass

from pyxa.core.config import get_config, BrainProvider

logger = logging.getLogger("PyXA.Brain")

# ============================================================================
# BRAIN PROVIDER INTERFACE
# ============================================================================

class BaseBrainProvider(ABC):
    """Abstract base class for brain providers."""
    
    @abstractmethod
    def predict(self, system_prompt: str, user_query: str) -> Dict[str, Any]:
        """Generate a JSON response from the LLM."""
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """Check if this provider is ready to use."""
        pass
    
    def get_token_usage(self) -> Tuple[int, int]:
        """Return (input_tokens, output_tokens) from last request."""
        return (0, 0)


# ============================================================================
# LOCAL BRAIN (Llama.cpp)
# ============================================================================

class LocalBrain(BaseBrainProvider):
    """Local LLM using llama-cpp-python."""
    
    def __init__(self, model_path: Optional[str] = None):
        self.model = None
        self._model_loaded = False
        self._load_lock = threading.Lock()
        self._last_tokens = (0, 0)
        
        # Get config
        config = get_config().config.brain
        
        # Resolve model path
        if model_path:
            self._model_path = model_path
        elif config.local_model_path:
            self._model_path = config.local_model_path
        else:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            self._model_path = os.path.join(base_dir, "assets", "models", "Qwen2.5-3B-Instruct-Q4_K_M.gguf")
        
        self._context_size = config.local_context_size
        self._max_tokens = config.max_tokens
        
        # Check llama availability
        try:
            from llama_cpp import Llama
            self._llama_available = True
        except ImportError:
            self._llama_available = False
            logger.warning("llama-cpp-python not installed. LocalBrain unavailable.")
    
    def is_available(self) -> bool:
        """Check if local model exists and llama is installed."""
        return self._llama_available and os.path.exists(self._model_path)
    
    def _ensure_loaded(self) -> bool:
        """Lazy load the model."""
        if self._model_loaded:
            return True
        
        if not self.is_available():
            return False
        
        with self._load_lock:
            if self._model_loaded:
                return True
            
            try:
                from llama_cpp import Llama
                logger.info(f"[LocalBrain] Loading model: {self._model_path}")
                
                self.model = Llama(
                    model_path=self._model_path,
                    n_ctx=self._context_size,
                    n_gpu_layers=0,
                    n_batch=128,
                    verbose=False
                )
                self._model_loaded = True
                logger.info("[LocalBrain] Model loaded successfully.")
                return True
                
            except Exception as e:
                logger.error(f"[LocalBrain] Failed to load: {e}")
                return False
    
    def predict(self, system_prompt: str, user_query: str) -> Dict[str, Any]:
        """Generate response using local Llama model."""
        if not self._ensure_loaded():
            return {"error": "LocalBrain not available", "thought": "Local model failed to load"}
        
        # Qwen-Instruct template
        full_prompt = (
            f"<|im_start|>system\n{system_prompt}\n"
            f"You must respond with valid JSON only.\n<|im_end|>\n"
            f"<|im_start|>user\n{user_query}<|im_end|>\n"
            f"<|im_start|>assistant\n"
        )
        
        try:
            output = self.model(
                full_prompt,
                max_tokens=self._max_tokens,
                stop=["<|im_end|>"],
                echo=False,
                temperature=0.1
            )
            
            response_text = output['choices'][0]['text'].strip()
            
            # Track tokens
            usage = output.get('usage', {})
            self._last_tokens = (
                usage.get('prompt_tokens', 0),
                usage.get('completion_tokens', 0)
            )
            
            # Parse JSON
            return self._parse_json(response_text)
            
        except Exception as e:
            logger.error(f"[LocalBrain] Inference failed: {e}")
            return {"error": f"Inference failed: {str(e)}"}
    
    def _parse_json(self, text: str) -> Dict[str, Any]:
        """Extract JSON from response text."""
        # Handle markdown fences
        if "```json" in text:
            start = text.find("```json") + 7
            end = text.rfind("```")
            text = text[start:end].strip()
        elif "```" in text:
            start = text.find("```") + 3
            end = text.rfind("```")
            text = text[start:end].strip()
        
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            logger.error(f"[LocalBrain] Invalid JSON: {text[:100]}...")
            return {"error": "Invalid JSON output", "raw": text}
    
    def get_token_usage(self) -> Tuple[int, int]:
        return self._last_tokens
    
    def unload(self):
        """Free memory by unloading model."""
        with self._load_lock:
            if self.model:
                del self.model
                self.model = None
                self._model_loaded = False
                import gc
                gc.collect()
                logger.info("[LocalBrain] Model unloaded.")


# ============================================================================
# CLOUD BRAIN (OpenAI-compatible)
# ============================================================================

class CloudBrain(BaseBrainProvider):
    """Cloud LLM using OpenAI-compatible API."""
    
    def __init__(self):
        self._client = None
        self._last_tokens = (0, 0)
        self._load_config()
    
    def _load_config(self):
        """Load settings from config."""
        config = get_config().config.brain
        
        # Phase 12: Secrets Manager Integration (Zero-Trust)
        from pyxa.core.secrets import get_secret
        
        # Heuristic to find correct key
        key = None
        if "groq.com" in config.base_url:
            key = get_secret("GROQ_API_KEY")
        elif "deepseek" in config.base_url:
            key = get_secret("DEEPSEEK_API_KEY")
        elif "openai.com" in config.base_url:
            key = get_secret("OPENAI_API_KEY")
        elif "googleapis" in config.base_url: # Gemini
            key = get_secret("GEMINI_API_KEY")
            
        # Fallback to config or override
        self._api_key = key if key else config.api_key
        
        self._base_url = config.base_url
        self._model = config.model
        self._max_tokens = config.max_tokens
        self._temperature = config.temperature
        self._max_retries = config.max_retries
        self._retry_delay = config.retry_delay
    
    def is_available(self) -> bool:
        """Check if API key is configured."""
        self._load_config()  # Refresh config
        return bool(self._api_key)
    
    def _get_client(self):
        """Lazy load OpenAI client."""
        if self._client is None:
            try:
                from openai import OpenAI
                self._client = OpenAI(
                    api_key=self._api_key,
                    base_url=self._base_url
                )
            except ImportError:
                logger.error("openai package not installed. Run: pip install openai")
                return None
        return self._client
    
    def predict(self, system_prompt: str, user_query: str) -> Dict[str, Any]:
        """Generate response using cloud API."""
        self._load_config()  # Refresh in case settings changed
        
        if not self.is_available():
            return {"error": "CloudBrain: No API key configured"}
        
        client = self._get_client()
        if not client:
            return {"error": "CloudBrain: OpenAI client not available"}
        
        messages = [
            {"role": "system", "content": system_prompt + "\nYou must respond with valid JSON only."},
            {"role": "user", "content": user_query}
        ]
        
        # Retry logic
        last_error = None
        for attempt in range(self._max_retries):
            try:
                response = client.chat.completions.create(
                    model=self._model,
                    messages=messages,
                    max_tokens=self._max_tokens,
                    temperature=self._temperature,
                    response_format={"type": "json_object"}  # Force JSON mode if supported
                )
                
                # Track tokens
                if response.usage:
                    self._last_tokens = (
                        response.usage.prompt_tokens,
                        response.usage.completion_tokens
                    )
                
                content = response.choices[0].message.content
                return self._parse_json(content)
                
            except Exception as e:
                last_error = str(e)
                logger.warning(f"[CloudBrain] Attempt {attempt+1} failed: {e}")
                
                # Exponential backoff
                if attempt < self._max_retries - 1:
                    time.sleep(self._retry_delay * (2 ** attempt))
        
        return {"error": f"CloudBrain failed after {self._max_retries} retries: {last_error}"}
    
    def _parse_json(self, text: str) -> Dict[str, Any]:
        """Parse JSON from response."""
        if not text:
            return {"error": "Empty response from Cloud"}
        
        # Handle markdown fences
        text = text.strip()
        if text.startswith("```json"):
            text = text[7:]
        if text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()
        
        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            logger.error(f"[CloudBrain] Invalid JSON: {text[:100]}...")
            return {"error": f"Invalid JSON: {e}", "raw": text}
    
    def get_token_usage(self) -> Tuple[int, int]:
        return self._last_tokens


# ============================================================================
# HYBRID BRAIN (Primary + Fallback)
# ============================================================================

class HybridBrain(BaseBrainProvider):
    """
    Hybrid brain with automatic fallback.
    Uses configured primary provider, falls back to secondary on failure.
    """
    
    def __init__(self):
        self.local_brain = LocalBrain()
        self.cloud_brain = CloudBrain()
        self._last_provider = None
        self._total_input_tokens = 0
        self._total_output_tokens = 0
    
    def is_available(self) -> bool:
        """At least one provider must be available."""
        return self.local_brain.is_available() or self.cloud_brain.is_available()
    
    def get_primary_provider(self) -> str:
        """Get the configured primary provider."""
        config = get_config().config.brain
        return config.provider
    
    def predict(self, system_prompt: str, user_query: str) -> Dict[str, Any]:
        """Route to appropriate brain with fallback."""
        primary = self.get_primary_provider()
        
        # Try primary first
        if primary == "cloud" and self.cloud_brain.is_available():
            result = self.cloud_brain.predict(system_prompt, user_query)
            if "error" not in result or "CloudBrain failed" not in result.get("error", ""):
                self._last_provider = "cloud"
                self._update_token_stats(self.cloud_brain)
                return result
            
            # Fallback to local
            logger.warning("[HybridBrain] Cloud failed, falling back to Local")
            if self.local_brain.is_available():
                result = self.local_brain.predict(system_prompt, user_query)
                self._last_provider = "local (fallback)"
                self._update_token_stats(self.local_brain)
                return result
        
        elif primary == "local" and self.local_brain.is_available():
            result = self.local_brain.predict(system_prompt, user_query)
            if "error" not in result:
                self._last_provider = "local"
                self._update_token_stats(self.local_brain)
                return result
            
            # Fallback to cloud
            logger.warning("[HybridBrain] Local failed, falling back to Cloud")
            if self.cloud_brain.is_available():
                result = self.cloud_brain.predict(system_prompt, user_query)
                self._last_provider = "cloud (fallback)"
                self._update_token_stats(self.cloud_brain)
                return result
        
        # Try whatever is available
        if self.cloud_brain.is_available():
            result = self.cloud_brain.predict(system_prompt, user_query)
            self._last_provider = "cloud"
            self._update_token_stats(self.cloud_brain)
            return result
        
        if self.local_brain.is_available():
            result = self.local_brain.predict(system_prompt, user_query)
            self._last_provider = "local"
            self._update_token_stats(self.local_brain)
            return result
        
        return {
            "error": "No brain provider available",
            "thought": "Neither Cloud nor Local brain is configured/available."
        }
    
    def _update_token_stats(self, brain: BaseBrainProvider):
        """Accumulate token usage."""
        inp, out = brain.get_token_usage()
        self._total_input_tokens += inp
        self._total_output_tokens += out
    
    def get_token_usage(self) -> Tuple[int, int]:
        """Return total session tokens."""
        return (self._total_input_tokens, self._total_output_tokens)
    
    def get_last_provider(self) -> Optional[str]:
        """Return which provider handled the last request."""
        return self._last_provider
    
    def reset_token_stats(self):
        """Reset token counters."""
        self._total_input_tokens = 0
        self._total_output_tokens = 0


# ============================================================================
# LEGACY COMPATIBILITY
# ============================================================================

class LlmEngine(HybridBrain):
    """
    Backwards-compatible wrapper for existing code.
    Inherits from HybridBrain for seamless transition.
    """
    
    def __init__(self, model_path: Optional[str] = None):
        super().__init__()
        
        # Override local model path if provided
        if model_path:
            self.local_brain._model_path = model_path
        
        logger.info("[LLM] HybridBrain engine initialized.")
    
    def unload(self):
        """Unload local model to free memory."""
        self.local_brain.unload()
