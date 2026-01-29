import unittest
from unittest.mock import MagicMock, patch
import numpy as np
import threading
import time
from pyxa.voice.ears import EarEngine

class TestEarEngine(unittest.TestCase):
    
    @patch('pyxa.voice.ears.pyaudio.PyAudio')
    @patch('pyxa.voice.ears.WhisperModel')
    def setUp(self, mock_whisper, mock_pyaudio):
        self.engine = EarEngine(model_size="tiny", device="cpu")
        self.mock_whisper_instance = mock_whisper.return_value
        self.mock_pyaudio_instance = mock_pyaudio.return_value
        
        # Mock device info
        self.mock_pyaudio_instance.get_default_input_device_info.return_value = {
            "name": "Mock Mic",
            "maxInputChannels": 1,
            "defaultSampleRate": 16000,
            "index": 0
        }
        
    def test_init(self):
        """Test initialization of Whisper and PyAudio."""
        self.assertIsNotNone(self.engine.model)
        self.assertFalse(self.engine.running)
        
    def test_mixdown_logic(self):
        """Test that stereo audio is correctly mixed down to mono."""
        # Setup engine parameters manually since we don't start stream
        self.engine.channels = 2
        self.engine.rate = 16000
        
        # Create a stereo buffer: Left=1.0, Right=0.0 -> Mean=0.5
        # 16-bit PCM scale: 1.0 -> 32767
        left_val = 32767
        right_val = 0
        
        # Interleaved [L, R, L, R ...]
        samples = [left_val, right_val] * 16000 # 1 second loud
        
        # Add 1.5 seconds of silence
        silence = [0, 0] * 24000
        
        raw_bytes_loud = np.array(samples, dtype=np.int16).tobytes()
        raw_bytes_silence = np.array(silence, dtype=np.int16).tobytes()
        
        # Inject into queue
        self.engine.audio_queue.put(raw_bytes_loud)
        self.engine.audio_queue.put(raw_bytes_silence)
        self.engine.running = True
        
        # Spy on _transcribe
        self.engine._transcribe = MagicMock()
        
        # Run process_queue for a moment in a thread
        t = threading.Thread(target=self.engine._process_queue)
        t.start()
        time.sleep(1) # Let it process
        self.engine.running = False
        t.join()
        
        # Verify _transcribe was called with mono data
        self.assertTrue(self.engine._transcribe.called)
        args, _ = self.engine._transcribe.call_args
        audio_data = args[0]
        
        # Check shape (should be flat)
        self.assertEqual(len(audio_data.shape), 1)
        # Check value (approx 0.5)
        self.assertAlmostEqual(audio_data[0], 0.5, delta=0.01)

if __name__ == '__main__':
    unittest.main()
