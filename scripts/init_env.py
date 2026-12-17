"""Create a private local config with a random signing key; never overwrite it."""
import secrets
from pathlib import Path

root = Path(__file__).resolve().parents[1]
target = root / ".env.local"
if target.exists():
    print(".env.local already exists; left unchanged.")
else:
    content = (root / ".env.example").read_text(encoding="utf-8")
    content = content.replace("SECRET_KEY=\n", "SECRET_KEY=" + secrets.token_urlsafe(48) + "\n")
    with target.open("x", encoding="utf-8") as stream:
        stream.write(content)
    print("Created .env.local with a random signing key. Add optional provider settings locally.")
