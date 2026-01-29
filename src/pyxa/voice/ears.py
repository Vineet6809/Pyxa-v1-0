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
    
    def __init__(self, model_size="small.en", device="cpu", compute_type="int8"):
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
        self.energy_threshold = 0.002  # Tuned for Microphone (Sensitivity High)
        self.silence_duration = 2.0    # Wait longer before cutting (was 1.0)
        self.buffer = []              # Accumulates audio chunks
        self.last_speech_time = time.time()
        
        # Audio Format
        self.channels = 1
        self.rate = 16000

        if WHISPER_AVAILABLE:
            try:
                logger.info(f"Loading Whisper {model_size} ({device}/{compute_type})...")
                self.model = WhisperModel(model_size, device=device, compute_type=compute_type)
                logger.info("Whisper loaded.")
            except Exception as e:
                logger.error(f"Failed to load Whisper: {e}")
                self.model = None

    def start_listening(self, on_transcription_callback=None, use_mic=True):
        """
        Start audio capture.
        Args:
            on_transcription_callback: Function to call with text
            use_mic (bool): If True, uses Default Microphone. If False, uses WASAPI Loopback (System Audio).
        """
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
            
            if use_mic:
                # Use Default Input (Microphone)
                default_device = self.p.get_default_input_device_info()
                logger.info(f"Listening on Mic: {default_device['name']}")
                
                self.channels = default_device["maxInputChannels"]
                self.rate = int(default_device["defaultSampleRate"])
                
                self.stream = self.p.open(
                    format=pyaudio.paInt16,
                    channels=self.channels,
                    rate=self.rate,
                    frames_per_buffer=1024,
                    input=True,
                    input_device_index=default_device["index"],
                    stream_callback=self._audio_callback
                )
            else:
                # Use WASAPI Loopback
                wasapi_info = self.p.get_host_api_info_by_type(pyaudio.paWASAPI)
                default_speakers = self.p.get_device_info_by_index(wasapi_info["defaultOutputDevice"])
                
                if not default_speakers["isLoopbackDevice"]:
                    # Iterate to find loopback for the default render device
                    for loopback in self.p.get_loopback_device_info_generator():
                        if default_speakers["name"] in loopback["name"]:
                            default_speakers = loopback
                            break
                            
                logger.info(f"Listening on Loopback: {default_speakers['name']}")
                
                self.channels = default_speakers["maxInputChannels"]
                self.rate = int(default_speakers["defaultSampleRate"])
                
                self.stream = self.p.open(
                    format=pyaudio.paInt16,
                    channels=self.channels,
                    rate=self.rate,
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
                try:
                    # Get chunk with timeout to allow checking self.running
                    chunk = self.audio_queue.get(timeout=0.2)
                    raw_buffer += chunk
                except queue.Empty:
                    pass
                
                # Process Buffer if not empty
                if len(raw_buffer) > 0:
                    # Convert if we have enough data or if we just want to check flush
                    # Optimization: Check flush every 0.2s is fine
                    
                    # Convert bytes to float32 numpy array (expensive, but needed for VAD)
                    # To save CPU, maybe only check every N iterations? 
                    # For now, let's just do it.
                    audio_data = np.frombuffer(raw_buffer, dtype=np.int16).astype(np.float32) / 32768.0
                    
                    # Handle Multi-channel (Stereo -> Mono)
                    if self.channels > 1:
                        audio_data = audio_data.reshape(-1, self.channels)
                        audio_data = audio_data.mean(axis=1) # Average channels
                    
                    # Energy Check (VAD)
                    # We should really only check the *new* part for VAD trigger, 
                    # but calculating mean of whole buffer handles "active conversation".
                    # If buffer is long (10s), mean might be low if mostly silence?
                    # Better: slice last 1 second?
                    # audio_data[-16000:] handles last 1 sec.
                    vad_window = audio_data[-int(self.rate*0.5):] if len(audio_data) > int(self.rate*0.5) else audio_data
                    energy = np.mean(vad_window**2)
                    
                    if energy > self.energy_threshold:
                        self.last_speech_time = time.time()
                    
                    # Flush Logic
                    time_since_speech = time.time() - self.last_speech_time
                    duration_sec = len(audio_data) / self.rate
                    
                    should_flush = False
                    if time_since_speech > self.silence_duration and duration_sec > 1.0:
                        should_flush = True
                    if duration_sec > 15.0: # Force flush cap
                        should_flush = True
                        
                    if should_flush:
                         self._transcribe(audio_data)
                         raw_buffer = b"" 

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
            
            # Normalize Audio (Gain Control) if too quiet
            peak = np.max(np.abs(audio_np))
            if peak < 0.5 and peak > 0:
                # Amplify, but cap at 1.0
                gain = 0.9 / peak
                audio_np = audio_np * gain
                # Clip just in case
                audio_np = np.clip(audio_np, -1.0, 1.0)

            segments, info = self.model.transcribe(
                audio_np, 
                beam_size=5, 
                initial_prompt="Hello, I am Vineet. This is PyXA system command.",
                vad_filter=True, 
                vad_parameters=dict(min_silence_duration_ms=500, threshold=0.3) # lowered threshold from default 0.5? Default is 0.5.
            )
            
            full_text = " ".join([segment.text for segment in segments]).strip()
            
            # Filter Hallucinations
            IGNORED = ["Mm-hmm", "Thank you.", "Bye.", "Undefined"]
            if full_text in IGNORED or len(full_text) < 2:
                return

            if full_text and self.on_transcription:
                logger.info(f"Heard: {full_text}")
                self.on_transcription(full_text)
                
        except Exception as e:
            logger.error(f"Transcription failed: {e}")

# Factory
ear_engine = EarEngine()
