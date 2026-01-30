import logging
import threading
import queue
import time
from typing import Optional, Tuple

try:
    import pyaudiowpatch as pyaudio
except ImportError:
    pyaudio = None

try:
    from RealtimeSTT import AudioToTextRecorder
    _HAS_REALTIMESTT = True
except ImportError:
    import traceback
    traceback.print_exc()
    _HAS_REALTIMESTT = False

logger = logging.getLogger("PyXA.Hearing")

class HearingSystem:
    def __init__(self, model: str = "tiny.en", wake_word: str = "Jarvis"):
        self.running = False
        self.command_queue = queue.Queue()
        self.is_agent_speaking = False
        self.wake_word = wake_word
        self.model = model
        
        # Recorders
        self.mic_recorder = None
        self.sys_recorder = None
        
        # Threads
        self.mic_thread = None
        self.sys_thread = None

        if not _HAS_REALTIMESTT:
            logger.critical("RealtimeSTT library missing. Hearing Disabled.")
            return

        # 1. Initialize Microphone (User Ear)
        try:
            # -1 usually picks default, but explicit is safer if needed. 
            # RealtimeSTT uses PyAudio internally.
            logger.info("Initializing Mic Stream...")
            self.mic_recorder = AudioToTextRecorder(
                model=self.model,
                language="en",
                wake_words=self.wake_word,
                spinner=False,
                
                # Hardware / Perf
                compute_type="int8", 
                beam_size=1,            # Speed optimization
                
                # VAD & Wake Word
                wakeword_backend="openwakeword",
                wake_word_activation_delay=0,
                
                # Callbacks (Optional, using internal loop instead)
                debug_mode=False
            )
            logger.info("Mic Stream Online.")
        except Exception as e:
            logger.error(f"Mic Stream Init Failed: {e}")

        # 2. Initialize System Audio (Loopback)
        if pyaudio:
            try:
                loopback_idx = self._find_loopback_device()
                if loopback_idx is not None:
                    logger.info(f"Initializing System Stream (Device {loopback_idx})...")
                    self.sys_recorder = AudioToTextRecorder(
                        model=self.model,
                        language="en",
                        input_device_index=loopback_idx,
                        spinner=False,
                        compute_type="int8",
                        beam_size=1,
                        
                        # No Wake Word for System Audio (Scanning content)
                        # Or maybe we want to listen to video audio automatically?
                        # User didn't specify wake word for system, assumption: continuous listen.
                        enable_realtime_transcription=True
                    )
                    logger.info("System Stream Online.")
                else:
                    logger.warning("No Loopback Device Found.")
            except Exception as e:
                logger.error(f"System Stream Init Failed: {e}")
        else:
            logger.warning("pyaudiowpatch missing. System hearing disabled.")

    def _find_loopback_device(self) -> Optional[int]:
        p = pyaudio.PyAudio()
        idx = None
        try:
            # 1. Check Default Output (WASAPI)
            try:
                wasapi_info = p.get_host_api_info_by_type(pyaudio.paWASAPI)
                default_speakers = p.get_default_output_device_info()
                
                if not default_speakers["isLoopbackDevice"]:
                    # Iterate to find the loopback counterpart
                    for loopback in p.get_loopback_device_info_generator():
                        if default_speakers["name"] in loopback["name"]:
                            idx = loopback["index"]
                            break
                    if idx is None:
                         # Fallback: First available loopback
                         gen = p.get_loopback_device_info_generator()
                         first = next(gen, None)
                         if first: idx = first["index"]
                else:
                    idx = default_speakers["index"]
            except OSError:
                # WASAPI might not be default or available
                pass
                
        except Exception as e:
            logger.error(f"Loopback Discovery Error: {e}")
        finally:
            p.terminate()
        return idx

    def start(self):
        """Start listening threads"""
        self.running = True
        
        if self.mic_recorder:
            self.mic_thread = threading.Thread(target=self._mic_loop, daemon=True)
            self.mic_thread.start()
            
        if self.sys_recorder:
            self.sys_thread = threading.Thread(target=self._sys_loop, daemon=True)
            self.sys_thread.start()
            
        logger.info("Hearing System Started.")

    def stop(self):
        """Stop threads and shutdown recorders"""
        self.running = False
        
        if self.mic_recorder:
            self.mic_recorder.shutdown()
        if self.sys_recorder:
            self.sys_recorder.shutdown()
            
        logger.info("Hearing System Stopped.")

    def set_agent_speaking(self, speaking: bool):
        """Used to prevent self-hearing feedback loops"""
        self.is_agent_speaking = speaking

    def _mic_loop(self):
        while self.running and self.mic_recorder:
            try:
                # Blocks until text
                text = self.mic_recorder.text()
                if text:
                    text = text.strip()
                    if self._is_valid(text):
                        logger.info(f"USER Detected: {text}")
                        self.command_queue.put((text, "USER"))
            except Exception as e:
                logger.error(f"Mic Loop Error: {e}")
                time.sleep(1)

    def _sys_loop(self):
        while self.running and self.sys_recorder:
            try:
                # Check feedback flag
                if self.is_agent_speaking:
                    # If agent is speaking, we might want to pause or just discard.
                    # Since .text() blocks, we can't easily "pause" before it returns 
                    # unless we shutdown/restart or use a lower level API. 
                    # Discarding result is safer for now.
                    # Actually, if we are inside .text(), we are recording.
                    # If agent speaks, we pick it up. 
                    # We can try to rely on VAD or just discard result if flag was true continuously?
                    # Approximation: Discard result if flag is True.
                    pass

                text = self.sys_recorder.text()
                
                if self.is_agent_speaking:
                    # Discard reflection
                    continue
                    
                if text:
                    text = text.strip()
                    if self._is_valid(text):
                        logger.info(f"SYSTEM Detected: {text}")
                        # Prefix system audio? or just source.
                        self.command_queue.put((text, "SYSTEM"))
                        
            except Exception as e:
                logger.error(f"Sys Loop Error: {e}")
                time.sleep(1)

    def _is_valid(self, text: str) -> bool:
        if len(text) < 2: return False
        if "Thank you" in text and len(text) < 15: return False # Whisper hallucination
        if "Amara.org" in text: return False
        return True

    def listen(self) -> Optional[Tuple[str, str]]:
        """
        Returns (text, source) if available, else None.
        Non-blocking poll.
        """
        try:
            return self.command_queue.get_nowait()
        except queue.Empty:
            return None

    # Legacy support
    def text(self) -> Optional[str]:
        item = self.listen()
        if item:
            return item[0]
        return None
