"""Load local development settings without overriding deployment variables."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]


def load_settings() -> None:
    if os.getenv("JARVIS_LOAD_ENV", "true").lower() == "true":
        load_dotenv(ROOT / ".env.local", override=False)
