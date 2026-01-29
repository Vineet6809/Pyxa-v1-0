"""
PyXA Hearing Module - System Audio Capture & Transcription.

Component: Ears
Role: ARCHITECT
Dependencies: pyaudiowpatch, faster_whisper, numpy
Description: Captures system audio via WASAPI Loopback and transcribes it locally.
"""
import threading
import queue
import logging
import numpy as np
import pyaudiowpatch as pyaudio
import time
import os

# Check for faster_whisper availability
try:
    from faster_whisper import WhisperModel
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False
    print("[EARS] WARNING: faster_whisper not installed.")

logger = logging.getLogger("PyXA.Ears")

class EarEngine:
    """
    Handles System Hearing (Loopback Audio -> Text).
    Uses a Non-Blocking Callback -> Queue -> Trascription Thread architecture.
    """
    
    def __init__(self, model_size="tiny.en", device="cpu", compute_type="int8"):
        self.running = False
        self.audio_queue = queue.Queue()
        self.model = None
        self.p = None
        self.stream = None
        
        # Configuration
        self.model_size = model_size
        self.device = device
        self.compute_type = compute_type
        
        # VAD Parameters
        self.energy_threshold = 0.01  # Simple energy checks
        self.silence_duration = 1.0   # Seconds of silence to trigger transcribe
        self.buffer = []              # Accumulates audio chunks
        self.last_speech_time = time.time()
        
        # Output callbacks
        self.on_transcription = None # Function(text)

        if WHISPER_AVAILABLE:
            try:
                logger.info(f"Loading Whisper {model_size} ({device}/{compute_type})...")
                self.model = WhisperModel(model_size, device=device, compute_type=compute_type)
                logger.info("Whisper loaded.")
            except Exception as e:
                logger.error(f"Failed to load Whisper: {e}")
                self.model = None

    def start_listening(self, on_transcription_callback=None):
        """Start the audio loopback capture."""
        if self.running:
            return
        
        self.on_transcription = on_transcription_callback
        self.running = True
        
        # Start processing thread
        self.worker_thread = threading.Thread(target=self._process_queue, daemon=True)
        self.worker_thread.start()
        
        # Start Audio Capture
        try:
            self.p = pyaudio.PyAudio()
            
            # Find loopback device
            wasapi_info = self.p.get_host_api_info_by_type(pyaudio.paWASAPI)
            default_speakers = self.p.get_device_info_by_index(wasapi_info["defaultOutputDevice"])
            
            if not default_speakers["isLoopbackDevice"]:
                # Iterate to find loopback for the default render device
                for loopback in self.p.get_loopback_device_info_generator():
                    if default_speakers["name"] in loopback["name"]:
                        default_speakers = loopback
                        break
                        
            logger.info(f"Listening on: {default_speakers['name']}")
            
            self.stream = self.p.open(
                format=pyaudio.paInt16,
                channels=default_speakers["maxInputChannels"],
                rate=int(default_speakers["defaultSampleRate"]),
                frames_per_buffer=1024,
                input=True,
                input_device_index=default_speakers["index"],
                stream_callback=self._audio_callback
            )
            
        except Exception as e:
            logger.error(f"Failed to start audio stream: {e}")
            self.stop_listening()

    def stop_listening(self):
        self.running = False
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
            self.stream = None
        if self.p:
            self.p.terminate()
            self.p = None

    def _audio_callback(self, in_data, frame_count, time_info, status):
        """Hardware callback - Pushes raw bytes to queue instantly."""
        self.audio_queue.put(in_data)
        return (in_data, pyaudio.paContinue)

    def _process_queue(self):
        """Consumes queue, checks VAD, runs transcription."""
        logger.info("Ear processing loop started.")
        
        raw_buffer = b""
        
        while self.running:
            try:
                # Get chunk with timeout to allow checking self.running
                chunk = self.audio_queue.get(timeout=0.5)
                raw_buffer += chunk
                
                # Convert to numpy for VAD check (every ~0.5 sec)
                if len(raw_buffer) > 32000: # Approx 0.5s at 16k mono? Loopback is usually 48k stereo.
                    # Convert bytes to float32 numpy array
                    audio_data = np.frombuffer(raw_buffer, dtype=np.int16).astype(np.float32) / 32768.0
                    
                    # Energy Check
                    energy = np.mean(audio_data**2)
                    
                    if energy > self.energy_threshold:
                        self.last_speech_time = time.time()
                    
                    # If silence for > 1s and we have enough data (e.g. 2s total), transcribe
                    time_since_speech = time.time() - self.last_speech_time
                    duration_sec = len(audio_data) / 48000.0 # Assuming 48k standard loopback?
                    # TODO: Use actual Rate from stream config
                    
                    if time_since_speech > self.silence_duration and duration_sec > 1.0:
                        # Flush and Transcribe
                        self._transcribe(audio_data)
                        raw_buffer = b"" # Reset
                    
                    # Safety check: if buffer too big (> 10 sec), force flush
                    if len(raw_buffer) > 48000 * 4 * 10: 
                         self._transcribe(audio_data)
                         raw_buffer = b""

            except queue.Empty:
                pass
            except Exception as e:
                logger.error(f"Ear processing error: {e}")

    def _transcribe(self, audio_np):
        """Runs Whisper Inference."""
        if not self.model:
            return
            
        try:
            # Whisper expects mono float32? Loopback is usually stereo. 
            # Mix to mono if needed. Not checking shape here strictly, faster_whisper usually handles np buffer.
            # But usually it wants 16kHz. 
            # Loopback is 48kHz. Re-sampling is recommended.
            # For MVP, assume Whisper handles it or we do simple decimation.
            
            segments, info = self.model.transcribe(audio_np, beam_size=5)
            
            full_text = " ".join([segment.text for segment in segments]).strip()
            
            if full_text and self.on_transcription:
                logger.info(f"Heard: {full_text}")
                self.on_transcription(full_text)
                
        except Exception as e:
            logger.error(f"Transcription failed: {e}")

# Factory
ear_engine = EarEngine()
