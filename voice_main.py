"""
JARVIS Voice CLI - Groq powered
Run: python voice_main.py
     python voice_main.py --whisper   (use local Whisper instead of Google STT)
"""
import sys
from brain.llm import Brain
from voice.speaker import VoiceJARVIS
from utils.logger import get_logger

logger = get_logger("VoiceMain")


def main():
    use_whisper = "--whisper" in sys.argv

    if use_whisper:
        print("[INFO] Using local Whisper for speech recognition (offline mode)")
    else:
        print("[INFO] Using Google Speech API (requires internet)")
        print("[INFO] If speech isn't detected, try: python voice_main.py --whisper")

    try:
        print("[INFO] Loading Groq brain...")
        brain = Brain()
        print(f"[INFO] Brain ready: backend={brain.get_backend()}")

        voice = VoiceJARVIS(brain=brain, use_whisper=use_whisper)
        voice.run()

    except Exception as e:
        logger.error(f"Voice mode error: {e}")
        print(f"\n[ERROR] {e}")
        if "API" in str(e):
            print("Check your GROQ_API_KEY in .env.local")
        print("Ensure pyaudio and pyttsx3 are installed.")


if __name__ == "__main__":
    main()
