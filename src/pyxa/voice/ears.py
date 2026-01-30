import logging
try:
    import pyaudiowpatch as pyaudio
except ImportError:
    pyaudio = None
    logging.getLogger("PyXA.Hearing").warning("PyAudioWPatch not found. Loopback disabled.")
import threading
import time
import os
from typing import Optional, Callable

# Architect Role: Defensive Imports
try:
    from RealtimeSTT import AudioToTextRecorder
    _HAS_REALTIMESTT = True
except Exception as e:
    logging.getLogger("PyXA.Hearing").warning(f"RealtimeSTT Import Error: {e}")
    _HAS_REALTIMESTT = False

logger = logging.getLogger("PyXA.Hearing")

class HearingSystem: # Renamed from HearingEngine per prompt
    def __init__(self, 
                 model: str = "tiny.en", 
                 wake_words: list = ["Jarvis", "PyXA", "Computer"],
                 use_mic: bool = True,
                 silero_sensitivity: float = 0.4):
        """
        Architectural Implementation of the Hearing Module.
        Constraints: i5-1235U (INT8 quantization), Low VRAM.
        """
        if not _HAS_REALTIMESTT:
            logger.critical("RealtimeSTT library missing. Hearing disabled.")
            self.recorder = None
            return

        self.running = False
        self.wake_words = wake_words
        self.on_command_callback: Optional[Callable[[str], None]] = None
        self.is_listening_active = False # State flag for Wake Word vs Active Listening
        self._command_queue = [] # Buffer for polling interface

        # 1. Device Discovery
        self.device_index = self._get_device_index(use_mic)
        
        # 2. Initialize Recorder with Hardware Optimizations
        logger.info(f"Initializing Hearing System (Model: {model}, Device: {self.device_index})...")
        try:
            self.recorder = AudioToTextRecorder(
                model=model,
                input_device_index=self.device_index,
                spinner=False,
                debug_mode=False,
                language="en",
                
                
                # Performance / Hardware Constraints
                compute_type="int8",      # Critical for i5-1235U CPU inference
                
                # VAD & Wake Word
                silero_sensitivity=silero_sensitivity,
                wake_words=self.wake_words[0] if self.wake_words else None,
                wake_word_activation_delay=0, # Instant trigger
                wakeword_backend="openwakeword", # Explicit backend required
                
                # Callbacks
                on_recording_start=self._on_recording_start,
                on_recording_stop=self._on_recording_stop,
                on_wakeword_detected=self._on_wakeword_detected
            )
            logger.info("RealtimeSTT Hearing System Online.")
        except Exception as e:
            logger.critical(f"Hearing System Init Failed: {e}")
            self.recorder = None

    def _get_device_index(self, use_mic: bool) -> Optional[int]:
        """
        Robustly finds the audio device index.
        - use_mic=True: Default Input
        - use_mic=False: WASAPI Loopback (System Audio)
        """
        p = pyaudio.PyAudio()
        idx = None
        try:
            if use_mic:
                info = p.get_default_input_device_info()
                idx = info['index']
                logger.info(f"Microphone: {info['name']} (Index {idx})")
            else:
                # Loopback Logic (System Ear)
                wasapi_info = p.get_host_api_info_by_type(pyaudio.paWASAPI)
                default_speakers = p.get_default_output_device_info()
                
                if not default_speakers["isLoopbackDevice"]:
                    target_name = default_speakers["name"]
                    found = False
                    for loopback in p.get_loopback_device_info_generator():
                        if target_name in loopback["name"]:
                            idx = loopback["index"]
                            logger.info(f"Loopback Found: {loopback['name']} (Index {idx})")
                            found = True
                            break
                    if not found:
                        logger.warning("Exact loopback match not found. Using default loopback generator.")
                        # Fallback: take first loopback
                        first = next(p.get_loopback_device_info_generator(), None)
                        if first:
                            idx = first['index']
                            logger.info(f"Fallback Loopback: {first['name']} (Index {idx})")
                else:
                    idx = default_speakers["index"]
                    logger.info(f"Default Output is Loopback: {default_speakers['name']} (Index {idx})")
                    
        except Exception as e:
            logger.error(f"Audio Device Discovery Error: {e}")
        finally:
            p.terminate()
        return idx

    def start(self, callback: Callable[[str], None]):
        """Starts the main listening thread."""
        if not self.recorder:
            return
            
        self.on_command_callback = callback
        self.running = True
        
        # Start non-blocking thread
        self.thread = threading.Thread(target=self._process_loop, daemon=True)
        self.thread.start()
        logger.info(f"Hearing Loop Started. Waiting for: {self.wake_words}")

    def stop(self):
        self.running = False
        if self.recorder:
            self.recorder.shutdown()
        logger.info("Hearing System Shutdown.")

    def _process_loop(self):
        """
        Continuously capture text.
        Logic:
        - If wake words are set, RealtimeSTT filters automatically? 
          Actually, RealtimeSTT's behavior with wake_words is:
          It waits for wake word, THEN records specific command.
        """
        while self.running and self.recorder:
            try:
                # text() blocks until a sentence is finalized
                text = self.recorder.text()
                
                if text:
                    self._handle_transcription(text)
                    
            except Exception as e:
                logger.error(f"Hearing Loop Error: {e}")
                time.sleep(1)

    def _handle_transcription(self, text: str):
        text = text.strip()
        if not text: 
            return
            
        # Hallucination Filter (Whisper specifics)
        if "Thank you" in text and len(text) < 15:
            return 
        if "Amara.org" in text:
            return
            
        logger.info(f"Heard: '{text}'")
        
        # If we reached here, RealtimeSTT (if configured with wake words) 
        # has already validated the input context, OR we are in continuous mode.
        if self.on_command_callback:
            self.on_command_callback(text)
        
        # Store for polling (Agent Loop integration)
        self._command_queue.append(text)

    def text(self) -> Optional[str]:
        """
        Polls for the latest command.
        Returns the command string if available, else None.
        Internal queue is cleared on read (consumes command).
        """
        if self._command_queue:
            return self._command_queue.pop(0) # FIFO
        return None

    # --- Callbacks ---
    def _on_wakeword_detected(self):
        logger.info(f"Wake Word Detected! Active Listening...")
        self.is_listening_active = True
        # Optional: Play a sound here?

    def _on_recording_start(self):
        # UI Signal: Ears Perked
        pass

    def _on_recording_stop(self):
        # UI Signal: Processing
        pass
