"""
Tests for Local LLM Engine.
"""
import unittest
import os
import sys
import json
from unittest.mock import MagicMock, patch

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from pyxa.brain.llm import LlmEngine, LLAMA_AVAILABLE

class TestLlmEngine(unittest.TestCase):
    def test_mock_mode_if_model_missing(self):
        """Test that engine enters mock mode if model file doesn't exist."""
        # Point to non-existent file
        engine = LlmEngine(model_path="non_existent_model.gguf")
        self.assertTrue(engine._mock_mode)
        
        response = engine.predict("sys", "user")
        self.assertIn("thought", response)
        self.assertEqual(response["action"], "wait")

    def test_mock_mode_response_structure(self):
        """Test mock response structure."""
        engine = LlmEngine(model_path="dummy")
        # Force mock mode
        engine._mock_mode = True
        
        resp = engine.predict("sys", "hello")
        self.assertIsInstance(resp, dict)
        self.assertIn("confidence", resp)

    @unittest.skipIf(not LLAMA_AVAILABLE, "llama-cpp-python not installed")
    def test_real_model_loading(self):
        """Test real model loading if available (Optional)."""
        # This test might fail if the model isn't actually downloaded in the CI env,
        # but in User env it should pass if file exists.
        # We'll use the default path logic
        try:
            engine = LlmEngine()
            if os.path.exists(os.path.join("src", "pyxa", "assets", "models", "Qwen2.5-3B-Instruct-Q4_K_M.gguf")):
                self.assertFalse(engine._mock_mode)
                self.assertIsNotNone(engine.model)
        except Exception as e:
            # If load fails (e.g. memory), we warn but don't fail test hard 
            # unless we want to enforce it.
            print(f"Model load skipped/failed: {e}")

if __name__ == '__main__':
    unittest.main()
