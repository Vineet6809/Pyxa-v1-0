"""
PyXA Configuration Manager.
Handles persistent settings for Brain provider, API keys, and UI preferences.
"""
import os
import json
import logging
from dataclasses import dataclass, field, asdict
from typing import Optional, Literal
from enum import Enum

logger = logging.getLogger("PyXA.Config")


class BrainProvider(str, Enum):
    """Available brain providers."""
    LOCAL = "local"
    CLOUD = "cloud"


@dataclass
class BrainConfig:
    """Configuration for the Brain (LLM) subsystem."""
    provider: str = "cloud"  # "local" or "cloud"
    
    # Cloud settings
    api_key: str = ""
    base_url: str = "https://api.deepseek.com"  # DeepSeek default, OpenAI-compatible
    model: str = "deepseek-chat"
    
    # Local settings
    local_model_path: str = ""
    local_context_size: int = 4096
    
    # Performance
    max_tokens: int = 512
    temperature: float = 0.1
    streaming: bool = True
    
    # Retry logic
    max_retries: int = 3
    retry_delay: float = 1.0


@dataclass
class UIConfig:
    """Configuration for UI preferences."""
    theme: str = "dark"  # "dark", "light", "system"
    voice_input_enabled: bool = True
    voice_output_enabled: bool = True
    avatar_visible: bool = True
    show_token_counter: bool = True


@dataclass
class NetworkConfig:
    """Configuration for Phase 16 Network features."""
    moltbook_enabled: bool = False  # Opt-in Social Layer


@dataclass
class AppConfig:
    """Root configuration object."""
    brain: BrainConfig = field(default_factory=BrainConfig)
    ui: UIConfig = field(default_factory=UIConfig)
    network: NetworkConfig = field(default_factory=NetworkConfig)
    
    # Metadata
    version: str = "1.0.0"


class ConfigManager:
    """
    Manages loading, saving, and accessing configuration.
    Persists to data/brain_config.json.
    """
    
    DEFAULT_CONFIG_PATH = "data/brain_config.json"
    
    def __init__(self, config_path: Optional[str] = None):
        self.config_path = config_path or self.DEFAULT_CONFIG_PATH
        self.config: AppConfig = AppConfig()
        self._ensure_data_dir()
        self.load()
    
    def _ensure_data_dir(self):
        """Create data directory if it doesn't exist."""
        data_dir = os.path.dirname(self.config_path)
        if data_dir and not os.path.exists(data_dir):
            os.makedirs(data_dir, exist_ok=True)
            logger.info(f"Created config directory: {data_dir}")
    
    def load(self) -> AppConfig:
        """Load configuration from JSON file."""
        if not os.path.exists(self.config_path):
            logger.info("No config file found. Using defaults.")
            self.save()  # Create default config
            return self.config
        
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Parse nested configs
            brain_data = data.get("brain", {})
            ui_data = data.get("ui", {})
            network_data = data.get("network", {})
            
            self.config = AppConfig(
                brain=BrainConfig(**brain_data),
                ui=UIConfig(**ui_data),
                network=NetworkConfig(**network_data),
                version=data.get("version", "1.0.0")
            )
            logger.info(f"Config loaded: provider={self.config.brain.provider}")
            
        except Exception as e:
            logger.error(f"Failed to load config: {e}. Using defaults.")
            self.config = AppConfig()
        
        return self.config
    
    def save(self) -> bool:
        """Save configuration to JSON file."""
        try:
            data = {
                "brain": asdict(self.config.brain),
                "ui": asdict(self.config.ui),
                "network": asdict(self.config.network),
                "version": self.config.version
            }
            
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2)
            
            logger.info(f"Config saved to {self.config_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to save config: {e}")
            return False
    
    def update_brain(self, **kwargs) -> None:
        """Update brain configuration fields."""
        for key, value in kwargs.items():
            if hasattr(self.config.brain, key):
                setattr(self.config.brain, key, value)
        self.save()
    
    def update_ui(self, **kwargs) -> None:
        """Update UI configuration fields."""
        for key, value in kwargs.items():
            if hasattr(self.config.ui, key):
                setattr(self.config.ui, key, value)
        self.save()

    def update_network(self, **kwargs) -> None:
        """Update Network configuration fields."""
        for key, value in kwargs.items():
            if hasattr(self.config.network, key):
                setattr(self.config.network, key, value)
        self.save()


# Global singleton instance
_config_manager: Optional[ConfigManager] = None


def get_config() -> ConfigManager:
    """Get the global ConfigManager instance."""
    global _config_manager
    if _config_manager is None:
        _config_manager = ConfigManager()
    return _config_manager


# Model presets for common providers
MODEL_PRESETS = {
    "deepseek": {
        "base_url": "https://api.deepseek.com",
        "models": ["deepseek-chat", "deepseek-coder"],
        "default": "deepseek-chat"
    },
    "openai": {
        "base_url": "https://api.openai.com/v1",
        "models": ["gpt-4o-mini", "gpt-4o", "gpt-3.5-turbo"],
        "default": "gpt-4o-mini"
    },
    "gemini": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "models": ["gemini-2.0-flash", "gemini-1.5-pro"],
        "default": "gemini-2.0-flash"
    },
    "groq": {
        "base_url": "https://api.groq.com/openai/v1",
        "models": ["llama-3.3-70b-versatile", "mixtral-8x7b-32768"],
        "default": "llama-3.3-70b-versatile"
    },
    "local": {
        "base_url": "",
        "models": ["Qwen2.5-3B-Instruct-Q4_K_M.gguf"],
        "default": "Qwen2.5-3B-Instruct-Q4_K_M.gguf"
    }
}
