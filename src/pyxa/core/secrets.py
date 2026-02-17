"""
PyXA Secrets Manager - Zero-Trust Key Storage.

Features:
- Encrypted storage using Fernet (symmetric encryption).
- Master Key stored in `data/master.key` (must be secured/gitignored).
- Secrets stored in `data/secrets.enc`.
- Supports direct key retrieval for API keys (Groq, DeepSeek, etc).
"""

import os
import json
import logging
from typing import Optional, Dict
from cryptography.fernet import Fernet

logger = logging.getLogger("PyXA.Secrets")

class SecretsManager:
    """
    Manages encrypted secrets.
    """
    
    DATA_DIR = "data"
    MASTER_KEY_FILE = "data/master.key"
    SECRETS_FILE = "data/secrets.enc"
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(SecretsManager, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
            
        self._ensure_data_dir()
        self._key = self._load_or_create_master_key()
        self._fernet = Fernet(self._key)
        self._cache: Dict[str, str] = {}
        self._load_secrets()
        
        # Load .env (Overwrites/Augments Secrets)
        # We do NOT save .env values to secrets.enc to keep .env as source of truth if used.
        # However, for get_secret to work, we need them in cache? 
        # Better: Merge .env into cache temporarily?
        self._load_env()
        
        self._initialized = True
        logger.info("[Secrets] SecretsManager initialized (Encrypted + .env)")

    def _load_env(self):
        """Load variables from .env file."""
        try:
            from dotenv import load_dotenv, find_dotenv
            load_dotenv()
            
            # Map known keys
            env_keys = [
                "GEMINI_API_KEY", "GROQ_API_KEY", "DEEPSEEK_API_KEY", "OPENAI_API_KEY"
            ]
            
            for k in env_keys:
                val = os.getenv(k)
                if val and val.strip():
                    if k not in self._cache or not self._cache[k]:
                        self._cache[k] = val
                        logger.info(f"[Secrets] Loaded {k} from .env")
                        
        except ImportError:
            logger.warning("[Secrets] python-dotenv not installed. Skipping .env load.")
        except Exception as e:
            logger.error(f"[Secrets] Error loading .env: {e}")

    def _ensure_data_dir(self):
        if not os.path.exists(self.DATA_DIR):
            os.makedirs(self.DATA_DIR, exist_ok=True)

    def _load_or_create_master_key(self) -> bytes:
        """Load master key or generate if missing."""
        if os.path.exists(self.MASTER_KEY_FILE):
            with open(self.MASTER_KEY_FILE, "rb") as f:
                return f.read()
        else:
            logger.info("[Secrets] Generating new Master Key...")
            key = Fernet.generate_key()
            with open(self.MASTER_KEY_FILE, "wb") as f:
                f.write(key)
            return key

    def _load_secrets(self):
        """Decrypt and load secrets into memory."""
        if not os.path.exists(self.SECRETS_FILE):
            self._cache = {}
            return

        try:
            with open(self.SECRETS_FILE, "rb") as f:
                encrypted_data = f.read()
                
            decrypted_data = self._fernet.decrypt(encrypted_data)
            self._cache = json.loads(decrypted_data.decode('utf-8'))
            
        except Exception as e:
            logger.error(f"[Secrets] Failed to decrypt secrets: {e}")
            self._cache = {}

    def _save_secrets(self):
        """Encrypt and save memory cache to disk."""
        try:
            data_str = json.dumps(self._cache)
            encrypted_data = self._fernet.encrypt(data_str.encode('utf-8'))
            
            with open(self.SECRETS_FILE, "wb") as f:
                f.write(encrypted_data)
                
        except Exception as e:
            logger.error(f"[Secrets] Failed to save secrets: {e}")

    def set_secret(self, key: str, value: str):
        """Set a secret and persist it."""
        self._cache[key] = value
        self._save_secrets()
        logger.info(f"[Secrets] Secret '{key}' updated.")

    def get_secret(self, key: str) -> Optional[str]:
        """Get a secret from cache."""
        return self._cache.get(key)


# Global Helper
_secrets_manager = None

def get_secret(key: str) -> Optional[str]:
    """Public API to get a secret."""
    global _secrets_manager
    if _secrets_manager is None:
        _secrets_manager = SecretsManager()
    return _secrets_manager.get_secret(key)

def set_secret(key: str, value: str):
    """Public API to set a secret."""
    global _secrets_manager
    if _secrets_manager is None:
        _secrets_manager = SecretsManager()
    _secrets_manager.set_secret(key, value)
