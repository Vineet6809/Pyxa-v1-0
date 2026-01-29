"""
Tests for Voice Layer (TTS).
Uses actual temporary files and persistent module mocks.
"""
import unittest
import numpy as np
from unittest.mock import MagicMock, patch
import sys
import os
import tempfile
import shutil

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

# PERSISTENT mock injection (stays in sys.modules)
mock_kokoro = MagicMock()
mock_sd = MagicMock()
sys.modules['kokoro_onnx'] = mock_kokoro
sys.modules['sounddevice'] = mock_sd

# NOW import the module (it will see the mocks)
from pyxa.voice.tts import TtsEngine

class TestTtsEngine(unittest.TestCase):
    def setUp(self):
        self.mock_kokoro_cls = mock_kokoro.Kokoro
        self.mock_sd = mock_sd
        
        # Create temp dir with dummy models
        self.test_dir = tempfile.mkdtemp()
        with open(os.path.join(self.test_dir, "kokoro-v0_19.onnx"), "w") as f:
            f.write("dummy")
        with open(os.path.join(self.test_dir, "voices.json"), "w") as f:
            f.write("{}")

    def tearDown(self):
        shutil.rmtree(self.test_dir)
        
    def test_voice_mixing(self):
        # Setup mock styles
        style_a = np.array([1.0, 1.0])
        style_b = np.array([0.0, 0.0])
        
        mock_k_instance = self.mock_kokoro_cls.return_value
        # Mock get_voice_style to return A then B
        mock_k_instance.get_voice_style.side_effect = [style_a, style_b]
        
        # Pass test dir
        engine = TtsEngine(item_repo_path=self.test_dir)
        
        # Check mixing logic: 0.6*A + 0.4*B
        expected = np.array([0.6, 0.6])
        
        self.assertIsNotNone(engine.mixed_voice)
        np.testing.assert_array_almost_equal(engine.mixed_voice, expected)

    def test_speak_playback(self):
        engine = TtsEngine(item_repo_path=self.test_dir)
        
        # Mock create return
        engine.kokoro.create.return_value = (np.array([0.1, 0.2]), 24000)
        
        engine.speak("Hello")
        
        self.mock_sd.play.assert_called_once()
        self.mock_sd.wait.assert_called_once()

if __name__ == '__main__':
    unittest.main()
