import asyncio
import winrt.windows.media.speechsynthesis as speech_synthesis

async def list_voices():
    synth = speech_synthesis.SpeechSynthesizer()
    print("Listing All Installed Voices:\n")
    
    voices = speech_synthesis.SpeechSynthesizer.all_voices
    for voice in voices:
        print(f"Name: {voice.display_name}")
        print(f"Language: {voice.language}")
        print(f"ID: {voice.id}")
        print("-" * 30)

if __name__ == "__main__":
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(list_voices())
