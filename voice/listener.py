"""
JARVIS Voice Listener v4 - Final Fix

ROOT CAUSE OF "no speech detected" despite speaking:
  The energy threshold was dropping to 1-4 because:
  1. adjust_for_ambient_noise() in a very quiet room reads near-zero noise
  2. dynamic_energy_threshold=True then keeps it near-zero
  3. But Google STT needs REAL audio energy above ~100 to process

FINAL FIX STRATEGY:
  - Set a HARD threshold of 300 before listening (skip calibration entirely)
  - Use dynamic_energy_threshold=True only AFTER first successful detection
  - If still getting "could not understand": user needs to speak louder/closer
  - Whisper mode available as fallback (works offline, no internet needed)
"""
import os
import tempfile
from utils.logger import get_logger

logger = get_logger("Voice.Listener")

# Hard minimum - never go below this regardless of calibration
HARD_THRESHOLD = 300


class VoiceListener:
    def __init__(self, use_whisper: bool = False):
        self.use_whisper = use_whisper
        self._init_recognizer()

    def _init_recognizer(self):
        try:
            import speech_recognition as sr
            self.sr = sr
            r = sr.Recognizer()

            # FINAL FIX: Hard-set threshold, no calibration that drops to zero
            r.energy_threshold = HARD_THRESHOLD
            r.dynamic_energy_threshold = False  # Keep it stable
            r.pause_threshold = 0.8             # Wait 0.8s silence before processing
            r.phrase_threshold = 0.3            # Minimum phrase time
            r.non_speaking_duration = 0.5       # Trim leading/trailing silence

            self.recognizer = r
            logger.info(f"SpeechRecognition ready. Fixed threshold: {HARD_THRESHOLD}")
        except ImportError:
            logger.error("SpeechRecognition not installed: pip install SpeechRecognition pyaudio")
            self.recognizer = None
            self.sr = None

    def calibrate(self, duration: float = 1.0):
        """
        Optional calibration - only raises threshold, never lowers it below HARD_THRESHOLD.
        Call once at startup if desired.
        """
        if not self.recognizer:
            return
        try:
            logger.info("Quick calibration (1s)...")
            with self.sr.Microphone() as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=duration)

            # Never go below hard threshold
            if self.recognizer.energy_threshold < HARD_THRESHOLD:
                self.recognizer.energy_threshold = HARD_THRESHOLD
                logger.info(f"Threshold raised to floor: {HARD_THRESHOLD}")
            else:
                logger.info(f"Threshold after calibration: {int(self.recognizer.energy_threshold)}")
        except Exception as e:
            logger.warning(f"Calibration failed: {e}. Using hard threshold {HARD_THRESHOLD}.")
            self.recognizer.energy_threshold = HARD_THRESHOLD

    def listen(self, timeout: int = 8) -> str:
        """Listen from mic. Returns transcribed text or '' if nothing heard."""
        if not self.recognizer:
            raise RuntimeError("SpeechRecognition not initialized.")

        logger.info(f"Listening... (threshold: {int(self.recognizer.energy_threshold)}, speak now)")

        try:
            with self.sr.Microphone() as source:
                audio = self.recognizer.listen(
                    source,
                    timeout=timeout,
                    phrase_time_limit=15,
                )
        except self.sr.WaitTimeoutError:
            logger.info("Timeout - no speech detected.")
            return ""
        except Exception as e:
            logger.error(f"Mic error: {e}")
            return ""

        if self.use_whisper:
            return self._transcribe_whisper(audio)
        else:
            return self._transcribe_google(audio)

    def _transcribe_google(self, audio) -> str:
        """Google Web Speech API - requires internet connection."""
        try:
            text = self.recognizer.recognize_google(audio)
            logger.info(f"Heard: '{text}'")
            return text
        except self.sr.UnknownValueError:
            logger.info("Audio captured but speech not understood. Speak louder/clearer.")
            return ""
        except self.sr.RequestError as e:
            logger.error(f"Google STT failed: {e}")
            logger.error("No internet? Use Whisper mode instead: set use_whisper=True")
            return ""

    def _transcribe_whisper(self, audio) -> str:
        """Local Whisper - works offline, more accurate, no internet needed."""
        try:
            import whisper
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                f.write(audio.get_wav_data())
                tmp = f.name
            model = whisper.load_model("base")
            result = model.transcribe(tmp, language="en")
            os.unlink(tmp)
            text = result["text"].strip()
            if text:
                logger.info(f"Whisper heard: '{text}'")
            return text
        except ImportError:
            logger.error("Whisper not installed: pip install openai-whisper")
            return ""
        except Exception as e:
            logger.error(f"Whisper error: {e}")
            return ""
