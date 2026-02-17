"""
PyXA Hearing System (Rescue Refactor)
Switched from RealtimeSTT (Brittle) to SpeechRecognition (Robust).

Uses Google Web Speech API for transcription (Reliable Fallback).
Local Whisper can be re-enabled later if 'openai-whisper' is installed.
"""
import logging
import threading
import queue
import time
from typing import Optional, Tuple

import speech_recognition as sr

logger = logging.getLogger("PyXA.Hearing")

class HearingSystem:
    def __init__(self, model: str = "tiny.en"):
        self.running = False
        self.command_queue = queue.Queue()
        self.is_agent_speaking = False
        
        # SpeechRecognition Objects
        self.recognizer = sr.Recognizer()
        self.recognizer.energy_threshold = 1000 # Adjust for quiet rooms
        self.recognizer.dynamic_energy_threshold = True
        
        self.mic_stop_fn = None
        self.sys_stop_fn = None
        
        print("[EARS] Initializing Hearing System (SpeechRecognition Backend)...")

    def start(self):
        """Start listening threads (Background listeners)"""
        self.running = True
        
        # 1. Microphone Listener (Device 1 - Intel Array)
        try:
            # Reverting to Device 1 (Intel Array) as confirmed by test_ears.py
            mic_idx = 1
            print(f"[EARS] Connecting to Microphone (Device {mic_idx} - Intel Array)...")
            
            self.mic_source = sr.Microphone(device_index=mic_idx)
            
            with self.mic_source as source:
                print("[EARS] Calibrating for ambient noise... (Please be quiet)")
                self.recognizer.adjust_for_ambient_noise(source, duration=1.0)
                
                # FIX: Clamp threshold if it gets too high (prevents deafness)
                if self.recognizer.energy_threshold > 3000:
                    print(f"[EARS] Calibration too high ({self.recognizer.energy_threshold}). Clamped to 3000.")
                    self.recognizer.energy_threshold = 3000
                else:
                    print(f"[EARS] Calibration Complete. threshold={self.recognizer.energy_threshold}")
            
            # Start background listener
            self.mic_stop_fn = self.recognizer.listen_in_background(
                self.mic_source, 
                self._mic_callback,
                phrase_time_limit=10
            )
            print("[EARS] Microphone Listening (Language: en-IN).")
            
        except Exception as e:
            logger.error(f"[EARS] Mic Init Failed: {e}")
            print(f"[EARS] Mic Start Error: {e}")
            # Try fallback to default
            try:
                print("[EARS] Retrying with Default Microphone...")
                self.mic_source = sr.Microphone()
                self.mic_stop_fn = self.recognizer.listen_in_background(
                    self.mic_source, 
                    self._mic_callback
                )
                print("[EARS] Default Microphone Listening.")
            except Exception as e2:
                print(f"[EARS] Default Mic Failed too: {e2}")

        # 2. System Audio (Disabled for Rescue Phase)
        # We need to stabilize input first.
        print("[EARS] System Audio Loopback DISABLED (Stability Rescue)")

    def stop(self):
        """Stop threads"""
        self.running = False
        if self.mic_stop_fn:
            self.mic_stop_fn(wait_for_stop=False)
        print("[EARS] Stopped.")

    def set_agent_speaking(self, speaking: bool):
        self.is_agent_speaking = speaking

    def _mic_callback(self, recognizer, audio):
        """Called when audio is captured."""
        if self.is_agent_speaking:
            # print("[EARS] Ignored (Agent Speaking)")
            return

        try:
            # Recognize using Google Speech (Online, Fast, Reliable)
            # PRO: Very accurate, low CPU. CON: Requires Internet.
            # Local fallback: recognize_sphinx (terrible) or whisper (needs install)
            
            # print("[EARS] Transcribing...")
            # Use en-IN for Indian English / Hinglish support
            print(f"[EARS] Sending {len(audio.get_raw_data())} bytes to Google...")
            text = recognizer.recognize_google(audio, language="en-IN")
            print(f"[EARS] Google Response: '{text}'")
            
            if text:
                # Wake Word Correction (Common Mishearings)
                text = text.replace("Picture", "Pyxa").replace("Pixar", "Pyxa").replace("Pixel", "Pyxa")
                
                print(f"[EARS] HEARD: '{text}'")
                logger.info(f"USER Detected: {text}")
                self.command_queue.put((text, "USER"))
                
        except sr.UnknownValueError:
            pass # No speech detected
        except sr.RequestError as e:
            print(f"[EARS] API Error: {e}")
        except Exception as e:
            print(f"[EARS] Processing Error: {e}")

    def listen(self) -> Optional[Tuple[str, str]]:
        """Non-blocking poll for Agent Loop."""
        try:
            return self.command_queue.get_nowait()
        except queue.Empty:
            return None

    # Legacy support
    def text(self) -> Optional[str]:
        item = self.listen()
        if item:
            return item[0]
