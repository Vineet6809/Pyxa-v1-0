import unittest
from unittest.mock import patch, MagicMock
import sys
import os

# Ensure src is in path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../src')))

from pyxa.brain.router import BrainRouter, RouterMode
import pyxa.brain.llm # Ensure module is loaded for patching

class TestHybridBrain(unittest.TestCase):
    
    def setUp(self):
        # Patch sys.modules to mock brains globally if needed, 
        # but since Router imports them inside __init__, we might need to patch where they are defined
        # or patch the class attributes after instantiation if possible, 
        # BUT better to patch the class constructors in `pyxa.brain.router` namespace or `pyxa.brain.llm`
        pass

    @patch('pyxa.brain.llm.LocalBrain')
    @patch('pyxa.brain.llm.CloudBrain')
    def test_local_success_auto(self, MockCloudBrain, MockLocalBrain):
        """Test that AUTO mode uses Local if it works."""
        # Setup Mocks
        local_instance = MockLocalBrain.return_value
        cloud_instance = MockCloudBrain.return_value
        
        local_instance.is_available.return_value = True
        local_instance.predict.return_value = {
            "thought": "Local thinking",
            "action": "reply", 
            "response": "Local response"
        }
        
        # Initialize Router (triggered imports happen here)
        router = BrainRouter()
        
        # Execute
        result = router.predict("sys", "user", mode="auto")
        
        # Verify
        self.assertEqual(result['response'], "Local response")
        self.assertEqual(router.get_last_provider(), "local")
        
        # Cloud should NOT be called
        cloud_instance.predict.assert_not_called()

    @patch('pyxa.brain.llm.LocalBrain')
    @patch('pyxa.brain.llm.CloudBrain')
    def test_fallback_invalid_json(self, MockCloudBrain, MockLocalBrain):
        """Test fallback to Cloud when Local returns invalid data."""
        # Setup Mocks
        local_instance = MockLocalBrain.return_value
        cloud_instance = MockCloudBrain.return_value
        
        local_instance.is_available.return_value = True
        cloud_instance.is_available.return_value = True
        
        # Local returns failure (simulated by missing 'action')
        local_instance.predict.return_value = {
            "thought": "I am confused",
            # Missing action -> Validation Error
        }
        
        # Cloud returns success
        cloud_instance.predict.return_value = {
            "thought": "Cloud thinking",
            "action": "reply",
            "response": "Cloud response"
        }
        
        # Initialize Router
        router = BrainRouter()
        
        # Execute
        result = router.predict("sys", "user", mode="auto")
        
        # Verify
        self.assertEqual(result['response'], "Cloud response")
        self.assertEqual(router.get_last_provider(), "cloud (fallback)")
        self.assertIn("Missing action", router.get_fallback_reason())
        
        # Both called
        local_instance.predict.assert_called_once()
        cloud_instance.predict.assert_called_once()

    @patch('pyxa.brain.llm.LocalBrain')
    @patch('pyxa.brain.llm.CloudBrain')
    def test_fallback_local_unavailable(self, MockCloudBrain, MockLocalBrain):
        """Test immediate Cloud usage if Local is unavailable."""
        # Setup Mocks
        local_instance = MockLocalBrain.return_value
        cloud_instance = MockCloudBrain.return_value
        
        local_instance.is_available.return_value = False
        cloud_instance.is_available.return_value = True
        
        cloud_instance.predict.return_value = {
            "thought": "Cloud thinking",
            "action": "reply",
            "response": "Cloud response"
        }
        
        # Initialize Router
        router = BrainRouter()
        
        # Execute
        result = router.predict("sys", "user", mode="auto")
        
        # Verify
        self.assertEqual(result['response'], "Cloud response")
        # Since Local wasn't even available, it just picks Cloud, not technically a "fallback" from a failed call
        # But logic says: if local.available -> try. No -> try cloud.
        # So last provider should be cloud (standard)
        # However, check implementation of _auto_route
        # if local.is_available(): ...
        # if cloud.is_available(): return _call_cloud
        
        self.assertEqual(router.get_last_provider(), "cloud") 

    @patch('pyxa.brain.llm.LocalBrain')
    @patch('pyxa.brain.llm.CloudBrain')
    def test_explicit_cloud_mode(self, MockCloudBrain, MockLocalBrain):
        """Test explicit Cloud mode ignores Local."""
        # Setup Mocks
        local_instance = MockLocalBrain.return_value
        cloud_instance = MockCloudBrain.return_value
        
        cloud_instance.predict.return_value = {"action": "cloud"}
        
        router = BrainRouter()
        result = router.predict("sys", "user", mode="cloud")
        
        self.assertEqual(result['action'], "cloud")
        local_instance.predict.assert_not_called()
        cloud_instance.predict.assert_called_once()

if __name__ == '__main__':
    unittest.main()
