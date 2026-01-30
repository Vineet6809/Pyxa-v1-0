import sys
import os

# Add project root to sys.path
sys.path.append(os.getcwd())

import logging
import time
import asyncio

# Setup Logging
logging.basicConfig(level=logging.INFO, format='%(name)s: %(message)s')
logger = logging.getLogger("VerifyPhase4")

def test_avatar():
    try:
        from src.pyxa.avatar.procedural import SineWaveAvatar
        avatar = SineWaveAvatar()
        
        # Simulate Audio
        chunks = [
            b'\x00' * 1024, # Silence
            b'\xff' * 1024  # Noise? (Wait, bytes are unsigned? np.frombuffer int16)
        ]
        
        logger.info("--- Testing Avatar ---")
        for chunk in chunks:
            res = avatar.process_audio(chunk)
            logger.info(f"Chunk -> {res['payload']['state']} (Amp: {res['payload']['amplitude']:.4f})")
            
        logger.info("Avatar Logic OK.\n")
    except ImportError as e:
        logger.error(f"Avatar Import Failed: {e}\n")

async def test_speech():
    try:
        from src.pyxa.voice.speech import HybridSpeechEngine
        engine = HybridSpeechEngine()
        
        logger.info("--- Testing Speech (Hybrid) ---")
        
        # Test 1: System
        logger.info("Speaking Neutral (System)...")
        await engine.speak("System voice test.", emotion="neutral")
        
        # Test 2: Emotional (requires Kokoro)
        # Check if loaded
        if engine.kokoro:
            logger.info("Speaking Happy (Kokoro)...")
            await engine.speak("I am very happy!", emotion="happy")
        else:
            logger.info("Skipping Emotional test (Kokoro not loaded).")
            
        # Test 3: Hinglish (Transliteration)
        logger.info("Speaking Hinglish (Transliteration)...")
        await engine.speak("kya haal hai", emotion="neutral")
            # Wait for audio to finish playing (as MediaPlayer is async)
        print("\n[Action Required] Verify you heard: 'System voice test', 'I am very happy', 'kya haal hai'")
        input("Press Enter after audio finishes... ")
        
        logger.info("Speech Logic OK.\n")
        
    except ImportError as e:
        logger.error(f"Speech Import Failed: {e}\n")

def test_hearing():
    try:
        from src.pyxa.voice.ears import HearingEngine
        # Mock RealtimeSTT if not present?
        # Actually verify if it loads.
        
        logger.info("--- Testing Hearing (RealtimeSTT) ---")
        ears = HearingEngine(model="tiny.en", use_mic=True)
        
        if ears.recorder:
            logger.info("RealtimeSTT Initialized.")
            ears.start_listening(lambda text: print(f"CALLBACK: {text}"))
            time.sleep(2)
            ears.stop_listening()
        else:
            logger.warning("RealtimeSTT failed to init (Check logs).")
            
        logger.info("Hearing Logic OK.\n")
        
    except Exception as e:
        logger.error(f"Hearing Test Failed: {e}\n")

if __name__ == "__main__":
    test_avatar()
    asyncio.run(test_speech())
    test_hearing()
