import unittest
from unittest.mock import MagicMock, patch
import sys
import os

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from pyxa.core.agent_loop import AgentLoop, LoopContext, AgentPhase
from pyxa.voice.ears import HearingSystem
from pyxa.voice.tts import VoiceEngine, TTSMode

class TestVoiceStack(unittest.TestCase):
    def setUp(self):
        # Mock dependencies modules before they are imported by AgentLoop
        self.mock_llm_patcher = patch('pyxa.core.agent_loop.LlmEngine')
        self.mock_execution_patcher = patch('pyxa.core.agent_loop.ExecutionEngine')
        
        self.mock_llm = self.mock_llm_patcher.start()
        self.mock_execution = self.mock_execution_patcher.start()
        
        # Mock Voice Stack
        self.mock_hearing = MagicMock(spec=HearingSystem)
        self.mock_voice = MagicMock(spec=VoiceEngine)
        
        # Inject mocks into AgentLoop
        with patch('pyxa.voice.HearingSystem', return_value=self.mock_hearing), \
             patch('pyxa.voice.VoiceEngine', return_value=self.mock_voice):
            self.agent = AgentLoop()
            
    def tearDown(self):
        self.mock_llm_patcher.stop()
        self.mock_execution_patcher.stop()
        
    def test_voice_stack_initialization(self):
        """Test that Hearing and Voice engines are initialized"""
        self.assertTrue(self.agent._voice_enabled)
        self.assertIsNotNone(self.agent.hearing_system)
        self.assertIsNotNone(self.agent.voice_engine)
        
    def test_observe_hearing(self):
        """Test _observe checks the ears"""
        # Setup: Ears hear "Hello Jarvis"
        self.agent.hearing_system.text.return_value = "Hello Jarvis"
        self.agent.hearing_system.running = True
        
        # Run Observe
        with patch.object(self.agent, '_run_async') as mock_run_async: 
            # Mock vision result
            mock_vision_result = MagicMock()
            mock_vision_result.timestamp = 123.0
            mock_vision_result.width = 1920
            mock_vision_result.height = 1080
            mock_vision_result.ocr_text = "Screen Text"
            mock_vision_result.ui_elements = []
            mock_run_async.return_value = mock_vision_result
            
            self.agent._observe()
            
        # Assertion: Voice command captured in context
        self.assertEqual(self.agent._context.voice_command, "Hello Jarvis")
        # Assertion: polled the ears
        self.agent.hearing_system.text.assert_called_once()
    
    def test_orient_injects_voice(self):
        """Test _orient injects voice command into prompt"""
        self.agent._context.voice_command = "Open Notepad"
        self.agent._context.ocr_data = {"text": "foo", "elements": []}
        
        self.agent._orient()
        
        self.assertIn("Open Notepad", self.agent._context.semantic_context)

if __name__ == '__main__':
    unittest.main()
