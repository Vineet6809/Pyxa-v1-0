import os
import logging
import google.generativeai as genai
from openai import OpenAI
from abc import ABC, abstractmethod
from pyxa.core.secrets import get_secret

# Logger setup
logger = logging.getLogger("PyXA.Brain.Providers")

class LLMProvider(ABC):
    @abstractmethod
    def predict(self, system_prompt: str, history: list) -> str:
        """
        Generate response from the provider.
        history: List of dicts [{"role": "user", "content": "..."}, ...]
        """
        pass

class GeminiProvider(LLMProvider):
    """
    Fast, Free, High-Context (1M tokens).
    Best for: OCR analysis, simple actions, JSON formatting.
    """
    def __init__(self, api_key=None):
        # Try SecretManager first, then Env, then direct arg
        raw_keys = api_key or get_secret("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY")
        
        self.api_keys = []
        if raw_keys:
            self.api_keys = [k.strip() for k in raw_keys.split(",") if k.strip()]
            
        if not self.api_keys:
            logger.warning("⚠️ GEMINI_API_KEY not found.")
        else:
            self._configure_key(self.api_keys[0])
            
    def _configure_key(self, key):
        try:
            genai.configure(api_key=key)
            # 2.5 Flash Found via Diagnostic Scan
            self.model = genai.GenerativeModel('gemini-2.5-flash')
            logger.info(f"GeminiProvider (2.5 Flash) initialized with key ...{key[-4:]}")
        except Exception as e:
            logger.error(f"Failed to configure Gemini: {e}")

    def predict(self, system_prompt: str, history: list) -> str:
        if not hasattr(self, 'model'):
             return '{"error": "Gemini not initialized"}'

        # Construct Prompt
        full_prompt = f"SYSTEM INSTRUCTIONS:\n{system_prompt}\n\nYou MUST respond with valid JSON only. Format:\n{{\"thought\": \"reasoning\", \"action\": \"action_name\", \"params\": {{...}}, \"target\": \"target_name\"}}\n\nCONVERSATION HISTORY:\n"
        for msg in history:
            role = msg.get('role', 'user').upper()
            content = msg.get('content', '')
            full_prompt += f"\n[{role}]: {content}"
        
        full_prompt += "\n\n[ASSISTANT]:"
        
        # Retry with Key Rotation
        last_error = None
        for i, key in enumerate(self.api_keys):
            try:
                if i > 0: # Reconfigure if rotating
                    self._configure_key(key)
                
                # Generate with JSON Mode (No strict schema to avoid 400s)
                response = self.model.generate_content(
                    full_prompt,
                    generation_config={"response_mime_type": "application/json"}
                )
                return response.text
                
            except Exception as e:
                err_str = str(e)
                logger.warning(f"⚠️ Gemini Key ...{key[-4:]} failed: {err_str}")
                last_error = err_str
                # Continue loop to next key
        
        # If all failed
        logger.error(f"❌ All Gemini Keys failed. Last error: {last_error}")
        # Raising exception triggers the Router's fallback logic (switch to Kimi)
        raise Exception(f"All Gemini Keys Failed: {last_error}")

class KimiProvider(LLMProvider):
    """
    Deep Reasoning, High Context (200k), Tool-Native.
    Hosted on Hugging Face Router.
    """
    def __init__(self, api_key=None):
        # Use HF_TOKEN for Hugging Face Inference
        self.api_key = api_key or get_secret("HF_TOKEN") or os.getenv("HF_TOKEN")
        
        if not self.api_key:
            logger.warning("⚠️ HF_TOKEN not found. Kimi brain will fail.")
            self.client = None
        else:
            self.client = OpenAI(
                api_key=self.api_key,
                base_url="https://router.huggingface.co/v1",
            )
            logger.info("KimiProvider (HF/Moonshot) initialized.")

    def predict(self, system_prompt: str, history: list) -> str:
        if not self.client:
             return '{"error": "Kimi/HF not initialized"}'

        try:
            # Hugging Face Router / Kimi
            schema_instruction = (
                "\nYou MUST respond with valid JSON only. "
                "Format: {\"thought\": \"reasoning\", \"action\": \"action_name\", "
                "\"params\": {...}, \"target\": \"target_name\"}"
            )
            
            # Inject schema into system prompt
            messages = [{"role": "system", "content": system_prompt + schema_instruction}] + history
            
            completion = self.client.chat.completions.create(
                model="moonshotai/Kimi-K2.5:novita",
                messages=messages,
                temperature=0.3,
                max_tokens=4000,
                response_format={"type": "json_object"} 
            )
            return completion.choices[0].message.content
        except Exception as e:
            logger.error(f"❌ Kimi Error: {e}")
            return '{"action": "wait", "thought": "Kimi Error: ' + str(e).replace('"', "'") + '"}'
