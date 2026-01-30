import logging
import pyaudiowpatch as pyaudio
import threading
import time

try:
    from RealtimeSTT import AudioToTextRecorder
except ImportError:
    AudioToTextRecorder = None

logger = logging.getLogger("PyXA.Hearing")

class HearingEngine:
    def __init__(self, model="small.en", use_mic=True):
        """
        Hearing Engine using RealtimeSTT.
        
        Args:
           model: Whisper model size
           use_mic: True for Microphone, False for System Loopback
        """
        self.recorder = None
        self.device_index = None
        self.on_text_callback = None
        self.running = False
        
        if AudioToTextRecorder is None:
            logger.error("RealtimeSTT not installed!")
            return

        # 1. Find Device Index
        self.p = pyaudio.PyAudio()
        try:
            if use_mic:
                # Default Mic
                info = self.p.get_default_input_device_info()
                self.device_index = info['index']
                logger.info(f"Hearing source: Microphone ({info['name']}) Index: {self.device_index}")
            else:
                # Loopback
                wasapi = self.p.get_host_api_info_by_type(pyaudio.paWASAPI)
                default_speakers = self.p.get_device_info_by_index(wasapi["defaultOutputDevice"])
                
                if not default_speakers["isLoopbackDevice"]:
                    found = False
                    for loopback in self.p.get_loopback_device_info_generator():
                        if default_speakers["name"] in loopback["name"]:
                            default_speakers = loopback
                            found = True
                            break
                    if not found:
                        logger.warning("Could not find specific loopback. Using default loopback logic?")
                
                self.device_index = default_speakers['index']
                logger.info(f"Hearing source: Loopback ({default_speakers['name']}) Index: {self.device_index}")

        except Exception as e:
            logger.error(f"Failed to find audio device: {e}")
        
        self.p.terminate() # RealtimeSTT creates its own PyAudio instance usually, or uses this index.

        # 2. Initialize Recorder
        # We delay initialization to start_listening to save resources? 
        # Or init here. RealtimeSTT loads model (Heavy).
        logger.info(f"Loading RealtimeSTT Model ({model})...")
        try:
            self.recorder = AudioToTextRecorder(
                model=model,
                input_device_index=self.device_index,
                spinner=False,
                debug_mode=False,
                language="en",
                compute_type="int8", # Optimized for i5-1235U
                # fast_sentence_end=True, # optional
                on_recording_start=self._on_recording_start,
                on_recording_stop=self._on_recording_stop
            )
            logger.info("RealtimeSTT Loaded.")
        except Exception as e:
            logger.error(f"RealtimeSTT Init Failed: {e}")
            self.recorder = None

    def start_listening(self, callback):
        """Starts the capture loop."""
        if not self.recorder:
            return
            
        self.on_text_callback = callback
        self.running = True
        
        # RealtimeSTT doesn't have a non-blocking "start" that runs forever in background?
        # It has .text(), .start(), .stop().
        # Actually .text() is blocking (returns one sentence).
        # To run continuously, I need a loop in a thread.
        
        self.thread = threading.Thread(target=self._pymp_loop, daemon=True)
        self.thread.start()
        logger.info("Hearing Started.")

    def stop_listening(self):
        self.running = False
        if self.recorder:
            self.recorder.shutdown() # or stop()
        logger.info("Hearing Stopped.")

    def _pymp_loop(self):
        """Continuous listening loop"""
        while self.running and self.recorder:
            try:
                # This blocks until a sentence is complete
                text = self.recorder.text()
                
                if text and self.on_text_callback:
                    # Filter Hallucinations (Still useful)
                    if len(text) > 2 and "Thank you" not in text:
                        logger.info(f"Heard: {text}")
                        self.on_text_callback(text)
                        
            except Exception as e:
                logger.error(f"Error in hearing loop: {e}")
                time.sleep(1)

    def _on_recording_start(self):
        # Can signal UI "Listening" state
        pass

    def _on_recording_stop(self):
        # Can signal UI "Processing" state
        pass
