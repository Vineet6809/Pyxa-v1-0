"""
PyXA Brain Router - Intelligent Model Selection

The Dual Brain Philosophy:
- "Privacy First, Power Second"
- Local (Qwen 2.5 3B) for OS commands, exact matching, private data
- Cloud (Groq/DeepSeek) for complex planning, creative writing, coding

Routing Modes:
- 'local': Force local model only
- 'cloud': Force cloud model only  
- 'auto': Local first, cloud fallback on failure/low confidence
"""

import logging
from typing import Dict, Any, Optional, Literal, Tuple
from enum import Enum
from abc import ABC, abstractmethod

logger = logging.getLogger("PyXA.Router")


class RouterMode(str, Enum):
    """Routing mode for brain selection."""
    AUTO = "auto"
    LOCAL = "local"
    CLOUD = "cloud"


class BaseBrainProvider(ABC):
    """Abstract base class for brain providers (duplicated to avoid circular import)."""
    
    @abstractmethod
    def predict(self, system_prompt: str, user_query: str) -> Dict[str, Any]:
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        pass
    
    def get_token_usage(self) -> Tuple[int, int]:
        return (0, 0)


class BrainRouter(BaseBrainProvider):
    """
    Intelligent router that selects between Local and Cloud brains.
    
    Implements the "Zero-Trust" principle:
    - Local brain is tried first (privacy/speed)
    - Invalid responses trigger automatic cloud fallback
    - User can override with explicit mode selection
    """
    
    def __init__(self):
        # Deferred import to break circular dependency
        from pyxa.brain.llm import LocalBrain, CloudBrain
        
        self._local = LocalBrain()
        self._cloud = CloudBrain()
        self._last_provider: Optional[str] = None
        self._last_fallback_reason: Optional[str] = None
        
        # Stats
        self._local_calls = 0
        self._cloud_calls = 0
        self._fallback_count = 0
        
        # Token Tracking
        self._total_input_tokens = 0
        self._total_output_tokens = 0
        
        logger.info("[Router] BrainRouter initialized (Local + Cloud)")
    
    def is_available(self) -> bool:
        """At least one brain must be available."""
        return self._local.is_available() or self._cloud.is_available()
    
    def predict(
        self, 
        system_prompt: str, 
        user_query: str,
        mode: Literal["auto", "local", "cloud"] = "auto"
    ) -> Dict[str, Any]:
        """
        Route prediction to appropriate brain.
        
        Args:
            system_prompt: System context for LLM
            user_query: User's query/command
            mode: Routing mode ('auto', 'local', 'cloud')
            
        Returns:
            Parsed JSON response from LLM
        """
        self._last_fallback_reason = None
        
        # Explicit Local Mode
        if mode == RouterMode.LOCAL or mode == "local":
            return self._call_local(system_prompt, user_query)
        
        # Explicit Cloud Mode
        if mode == RouterMode.CLOUD or mode == "cloud":
            return self._call_cloud(system_prompt, user_query)
        
        # Auto Mode: Local First with Cloud Fallback
        return self._auto_route(system_prompt, user_query)
    
    def _auto_route(self, system_prompt: str, user_query: str) -> Dict[str, Any]:
        """
        Adaptive routing logic.
        Respects 'config.brain.provider' preference.
        """
        # Deferred import to avoid circular dependency
        from pyxa.core.config import get_config
        
        # Get preference
        config = get_config().config.brain
        primary = config.provider
        
        # Strategy 1: Prefer Cloud
        if primary == "cloud":
            if self._cloud.is_available():
                result = self._call_cloud(system_prompt, user_query)
                if "error" not in result:
                    return result
                # Fallback to local
                logger.warning(f"[Router] Cloud failed, falling back to Local. Error: {result.get('error')}")
                self._last_fallback_reason = str(result.get('error'))
                self._fallback_count += 1
            
            if self._local.is_available():
                return self._call_local(system_prompt, user_query)
        
        # Strategy 2: Prefer Local (Default)
        else:
            if self._local.is_available():
                local_result = self._call_local(system_prompt, user_query)
                validation_error = self._validate_response(local_result)
                
                if validation_error is None:
                    return local_result
                
                # Fallback to Cloud
                logger.warning(f"[Router] Local failed validation: {validation_error}")
                self._last_fallback_reason = validation_error
                self._fallback_count += 1
                
                if self._cloud.is_available():
                    logger.info("[Router] Falling back to Cloud...")
                    self._last_provider = "cloud (fallback)"
                    return self._call_cloud(system_prompt, user_query)
                else:
                    return local_result

            # Local unavailable, try Cloud
            if self._cloud.is_available():
                return self._call_cloud(system_prompt, user_query)
        
        return {"error": "No brain available", "thought": "Neither Local nor Cloud is configured."}
    
    def _call_local(self, system_prompt: str, user_query: str) -> Dict[str, Any]:
        """Call local brain and track stats."""
        self._local_calls += 1
        result = self._local.predict(system_prompt, user_query)
        self._last_provider = "local"
        return result
    
    def _call_cloud(self, system_prompt: str, user_query: str) -> Dict[str, Any]:
        """Call cloud brain and track stats."""
        self._cloud_calls += 1
        result = self._cloud.predict(system_prompt, user_query)
        self._last_provider = "cloud"
        return result
    
    def _validate_response(self, response: Dict[str, Any]) -> Optional[str]:
        """
        Validate LLM response quality.
        
        Returns:
            None if valid, error message string if invalid
        """
        # Check for explicit errors
        if "error" in response:
            return f"Error in response: {response['error']}"
        
        # Check for empty/missing thought
        if not response.get("thought") and not response.get("reasoning"):
            return "Missing thought/reasoning"
        
        # Check for empty action
        action = response.get("action")
        if action is None:
            return "Missing action"
        
        # Check for raw (unparsed JSON)
        if "raw" in response:
            return "Unparsed JSON output"
        
        return None  # Valid
    
    def get_last_provider(self) -> Optional[str]:
        """Get which provider handled the last request."""
        return self._last_provider
    
    def get_fallback_reason(self) -> Optional[str]:
        """Get the reason for the last fallback (if any)."""
        return self._last_fallback_reason
    
    def get_stats(self) -> Dict[str, int]:
        """Get routing statistics."""
        return {
            "local_calls": self._local_calls,
            "cloud_calls": self._cloud_calls,
            "fallbacks": self._fallback_count
        }
    
    def get_token_usage(self):
        """Aggregate token usage from both brains."""
    def get_token_usage(self) -> Tuple[int, int]:
        """Aggregate token usage from both brains + internal cache."""
        local_tokens = self._local.get_token_usage()
        cloud_tokens = self._cloud.get_token_usage()
        
        # Add dynamic + cached (if we were caching, but for now just sum providers)
        # Note: LocalBrain/CloudBrain might need updating if they don't persist counters properly across reloads
        # but here we just aggregate what they report.
        return (
            local_tokens[0] + cloud_tokens[0] + self._total_input_tokens,
            local_tokens[1] + cloud_tokens[1] + self._total_output_tokens
        )
    
    def unload_local(self):
        """Unload local model to free memory."""
        self._local.unload()


# Singleton instance
_router: Optional[BrainRouter] = None

def get_router() -> BrainRouter:
    """Get the global BrainRouter instance."""
    global _router
    if _router is None:
        _router = BrainRouter()
    return _router
