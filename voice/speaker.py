"""
JARVIS Voice Speaker + Full Voice Loop v4
"""
from utils.logger import get_logger
logger = get_logger("Voice.Speaker")


class VoiceSpeaker:
    def __init__(self, rate: int = 175, volume: float = 1.0):
        try:
            import pyttsx3
            self.engine = pyttsx3.init()
            self.engine.setProperty("rate", rate)
            self.engine.setProperty("volume", volume)
            voices = self.engine.getProperty("voices")
            for v in voices:
                if any(n in v.name.lower() for n in ["david", "mark", "james", "male"]):
                    self.engine.setProperty("voice", v.id)
                    break
            logger.info(f"TTS engine ready. Rate={rate}")
        except ImportError:
            logger.error("pyttsx3 not installed: pip install pyttsx3")
            self.engine = None

    def speak(self, text: str):
        """Speak text aloud."""
        if not self.engine:
            print(f"[JARVIS VOICE] {text}")
            return
        # Truncate very long responses for voice
        if len(text) > 500:
            text = text[:500] + "... (truncated for voice)"
        self.engine.say(text)
        self.engine.runAndWait()


class VoiceJARVIS:
    """Full voice loop: listen → think (Gemini) → speak."""

    def __init__(self, brain, use_whisper: bool = False):
        self.brain = brain
        from voice.listener import VoiceListener
        self.listener = VoiceListener(use_whisper=use_whisper)
        self.speaker = VoiceSpeaker()
        self.logger = get_logger("VoiceJARVIS")

    def run(self):
        print("\n" + "=" * 55)
        print("  JARVIS Voice Mode — Speak naturally after 'Listening'")
        print("  Say 'exit' or 'quit' to stop")
        print("  Threshold is FIXED at 300 — speak at normal volume")
        print("=" * 55 + "\n")

        self.speaker.speak("JARVIS voice mode activated. I am listening.")

        consecutive_empty = 0

        while True:
            text = self.listener.listen(timeout=8)

            if not text:
                consecutive_empty += 1
                if consecutive_empty == 5:
                    self.speaker.speak("I'm still listening. Please speak clearly.")
                    consecutive_empty = 0
                continue

            consecutive_empty = 0
            print(f"You said: {text}")

            cmd = text.lower().strip()
            if cmd in ["exit", "quit", "goodbye", "bye", "stop", "jarvis stop"]:
                self.speaker.speak("Goodbye.")
                break

            self.logger.info(f"Processing: {text}")
            response = self.brain.think(text)
            print(f"JARVIS: {response}\n")
            self.speaker.speak(response)
