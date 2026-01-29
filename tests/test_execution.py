"""
Tests for Execution Engine (Safety Wrappers).
"""
import unittest
from unittest.mock import MagicMock, patch
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from pyxa.core.execution import ExecutionEngine
from pyxa.core import safety

class TestExecutionEngine(unittest.TestCase):
    def setUp(self):
        self.engine = ExecutionEngine()

    @patch('pyautogui.moveTo')
    @patch('pyautogui.click')
    @patch('pyxa.core.safety.is_kill_switch_engaged')
    def test_click_aborted_on_safe_trigger(self, mock_safety, mock_click, mock_move):
        # SIMULATE KILL SWITCH ENGAGED
        mock_safety.return_value = True
        
        result = self.engine.click(100, 100)
        
        self.assertFalse(result)
        mock_move.assert_not_called()
        mock_click.assert_not_called()

    @patch('pyautogui.moveTo')
    @patch('pyautogui.click')
    @patch('pyxa.core.safety.is_kill_switch_engaged')
    def test_click_execution_when_safe(self, mock_safety, mock_click, mock_move):
        # SIMULATE SAFE STATE
        mock_safety.return_value = False
        
        result = self.engine.click(100, 100)
        
        self.assertTrue(result)
        mock_move.assert_called_with(100, 100, duration=0.2)
        mock_click.assert_called_with(button='left')

    @patch('pyautogui.write')
    @patch('pyxa.core.safety.is_kill_switch_engaged')
    def test_type_aborted_mid_stream(self, mock_safety, mock_write):
        # 1. Entry check (False)
        # 2. Loop 'h' check (False) -> write('h')
        # 3. Loop 'e' check (True) -> abort
        mock_safety.side_effect = [False, False, True, True]
        
        result = self.engine.type_text("hello")
        
        self.assertFalse(result)
        # Should have written at least 1 char ('h') then aborted
        self.assertGreaterEqual(mock_write.call_count, 1)
        self.assertLess(mock_write.call_count, 5)

if __name__ == '__main__':
    unittest.main()
