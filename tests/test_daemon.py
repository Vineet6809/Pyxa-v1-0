import unittest
from unittest.mock import patch, MagicMock, AsyncMock
import sys
import os

# Ensure src is in path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../src')))

from pyxa.skills.app_workflows import skill_watch_youtube, skill_send_whatsapp

class TestDaemonSkills(unittest.TestCase):
    
    
    def setUp(self):
        # Patch sys.modules to mock libraries globally
        self.yt_dlp_mock = MagicMock()
        self.pyautogui_mock = MagicMock()
        self.webbrowser_mock = MagicMock()
        
        self.modules_patcher = patch.dict(sys.modules, {
            'yt_dlp': self.yt_dlp_mock,
            'pyautogui': self.pyautogui_mock,
            'webbrowser': self.webbrowser_mock
        })
        self.modules_patcher.start()
        
    def tearDown(self):
        self.modules_patcher.stop()

    @patch('pyxa.skills.app_workflows.subprocess.Popen')
    @patch('pyxa.utils.pwa_scanner.get_pwa_command')
    def test_watch_youtube_pwa_found(self, mock_get_pwa, mock_popen):
        # Setup mocks
        mock_get_pwa.return_value = 'chrome_proxy.exe --app-id=123'
        
        # Configure the mock yt_dlp
        mock_instance = self.yt_dlp_mock.YoutubeDL.return_value.__enter__.return_value
        mock_instance.extract_info.return_value = {'entries': [{'webpage_url': 'https://youtu.be/test'}]}
        
        # Execute
        result = skill_watch_youtube("test query")
        
        # Verify
        self.assertTrue(result['success'])
        self.assertEqual(result['method'], 'pwa')
        mock_popen.assert_called_once()
        args = mock_popen.call_args[0][0]
        self.assertIn('chrome_proxy.exe', args)
        self.assertIn('https://youtu.be/test', args)

    @patch('pyxa.utils.pwa_scanner.get_pwa_command')
    def test_watch_youtube_fallback(self, mock_get_pwa):
        # Setup mocks: PWA not found
        mock_get_pwa.return_value = None
        
        mock_instance = self.yt_dlp_mock.YoutubeDL.return_value.__enter__.return_value
        mock_instance.extract_info.return_value = {'webpage_url': 'https://youtu.be/fallback'}
        
        # Execute
        result = skill_watch_youtube("test fallback")
        
        # Verify
        self.assertTrue(result['success'])
        self.assertEqual(result['method'], 'browser_fallback')
        # Check global mock
        self.webbrowser_mock.open.assert_called_with('https://youtu.be/fallback')

    @patch('pyxa.vision.engine.vision_engine')
    @patch('pyxa.skills.launcher.skill_open_app')
    @patch('asyncio.run')
    def test_send_whatsapp_vision_flow(self, mock_async_run, mock_open_app, mock_vision):
        # Setup mocks
        mock_open_app.return_value = {"success": True}
        
        # Mock Vision Result
        mock_result = MagicMock()
        mock_result.ocr_text = "Search ... Vineet ... Message"
        mock_result.ui_elements = [
            {'text': 'Search', 'bbox': MagicMock(x=10, y=10, width=20, height=10)},
            {'text': 'Vineet', 'bbox': MagicMock(x=50, y=100, width=50, height=20)}
        ]
        
        # asyncio.run returns the result of the async call
        mock_async_run.return_value = mock_result
        
        # Execute
        result = skill_send_whatsapp("Vineet", "Hello World")
        
        # Verify result
        self.assertTrue(result['success'])
        self.assertEqual(result['status'], "Message sent via Vision Flow")
        
        # Verify interactions on the global pyautogui mock
        self.assertTrue(self.pyautogui_mock.click.called)
        self.assertTrue(self.pyautogui_mock.write.called)
        self.assertTrue(self.pyautogui_mock.press.called)

if __name__ == '__main__':
    unittest.main()
