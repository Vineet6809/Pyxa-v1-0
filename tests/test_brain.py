"""
Tests for the Cognitive Layer (Brain).
Verifies that the LLM engine produces valid JSON actions conforming to the schema.
"""
import unittest
import json
from unittest.mock import MagicMock, patch
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from pyxa.brain.llm import LlmEngine
from pyxa.brain.prompts import SYSTEM_PROMPT, ACTION_SCHEMA

class TestBrain(unittest.TestCase):
    def setUp(self):
        self.engine = LlmEngine(model_path="DUMMY_PATH")
        # Ensure we are in mock mode OR mocked real mode
        self.engine.model = MagicMock()
        self.engine._mock_mode = False  # pretend we have a model to test logic

    def test_json_parsing(self):
        """Test that the engine extracts JSON from markdown blocks."""
        # Mock raw LLM output
        mock_output = {
            'choices': [{
                'text': """
                Here is the action:
                ```json
                {
                    "thought": "I see the button.",
                    "action": "click",
                    "params": {"x": 100, "y": 200},
                    "target": "Submit Button",
                    "confidence": 0.9,
                    "expected_effect": "Form submits"
                }
                ```
                """
            }]
        }
        self.engine.model.return_value = mock_output
        
        response = self.engine.predict(SYSTEM_PROMPT, "User State...")
        
        self.assertIsInstance(response, dict)
        self.assertEqual(response["action"], "click")
        self.assertEqual(response["params"]["x"], 100)

    def test_malformed_json_handling(self):
        """Test graceful handling of bad JSON."""
        mock_output = {
            'choices': [{
                'text': "```json\n{ invalid json ...\n```"
            }]
        }
        self.engine.model.return_value = mock_output
        
        response = self.engine.predict(SYSTEM_PROMPT, "Input")
        
        self.assertIn("error", response)

    def test_mock_mode_fallback(self):
        """Test safe fallback when model missing."""
        self.engine._mock_mode = True
        response = self.engine.predict("sys", "user")
        self.assertEqual(response["action"], "wait")
        self.assertIn("thought", response)

if __name__ == '__main__':
    unittest.main()
