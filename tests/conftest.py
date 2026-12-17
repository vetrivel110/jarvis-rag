import os
import secrets
import sys
from pathlib import Path

# Test imports must never read developer credentials or download models.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["JARVIS_LOAD_ENV"] = "false"
os.environ["SECRET_KEY"] = secrets.token_urlsafe(48)
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ.pop("GROQ_API_KEY", None)
