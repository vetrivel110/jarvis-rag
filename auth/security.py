"""
JARVIS Auth — SQLite + bcrypt + JWT  (no TOTP, simple email+password)
"""
import os
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta, timezone
from typing import Optional

from utils.config import load_settings
load_settings()

from jose import JWTError, jwt
import bcrypt as _bcrypt

# ─── Config ───────────────────────────────────────────────
DB_PATH    = Path(__file__).resolve().parents[1] / "data" / "users.db"
SECRET_KEY = os.getenv("SECRET_KEY", "")
ALGORITHM  = "HS256"
TOKEN_TTL  = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 1440))   # 24 h

AVATAR_COLORS = [
    "#00d4ff", "#a78bfa", "#10b981",
    "#f59e0b", "#ef4444", "#ec4899", "#3b82f6",
]


# ─── Database setup ───────────────────────────────────────
def init_db() -> None:
    """Create the users table if it does not exist."""
    validate_secret()
    os.makedirs(str(DB_PATH.parent), exist_ok=True)
    with sqlite3.connect(str(DB_PATH)) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name     TEXT    NOT NULL,
                email         TEXT    UNIQUE NOT NULL,
                username      TEXT    UNIQUE NOT NULL,
                password_hash TEXT    NOT NULL,
                avatar_color  TEXT    NOT NULL DEFAULT '#00d4ff',
                created_at    TEXT    NOT NULL DEFAULT (datetime('now')),
                is_active     INTEGER NOT NULL DEFAULT 1
            )
        """)
        conn.commit()


def _conn():
    c = sqlite3.connect(str(DB_PATH))
    c.row_factory = sqlite3.Row
    return c


# ─── Crypto ───────────────────────────────────────────────
def validate_secret() -> None:
    if len(SECRET_KEY) < 32 or SECRET_KEY == "jarvis-super-secret-key-change-in-prod":
        raise RuntimeError("Set SECRET_KEY to a random value of at least 32 characters in .env.local.")


def hash_password(password: str) -> str:
    # bcrypt max is 72 bytes; encode to bytes and hash
    pw = password.encode("utf-8")
    if len(pw) > 72:
        raise ValueError("Password must be at most 72 UTF-8 bytes.")
    return _bcrypt.hashpw(pw, _bcrypt.gensalt(rounds=12)).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return _bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:
        return False


# ─── JWT ──────────────────────────────────────────────────
def create_access_token(data: dict,
                        expires_delta: Optional[timedelta] = None) -> str:
    validate_secret()
    payload = data.copy()
    payload["exp"] = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=TOKEN_TTL)
    )
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token: str) -> Optional[dict]:
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        return None


# ─── User operations ──────────────────────────────────────
def signup_user(full_name: str, email: str, password: str) -> dict:
    """Register a new user. Returns ``{access_token, user}``."""
    full_name = full_name.strip()
    email     = email.strip().lower()

    if not full_name:
        raise ValueError("Full name is required.")
    if "@" not in email or "." not in email.split("@")[-1]:
        raise ValueError("Please enter a valid email address.")
    if len(password) < 12:
        raise ValueError("Password must be at least 12 characters.")
    if len(password.encode("utf-8")) > 72:
        raise ValueError("Password must be at most 72 UTF-8 bytes.")

    username     = email.split("@")[0]
    avatar_color = AVATAR_COLORS[abs(hash(email)) % len(AVATAR_COLORS)]

    db = _conn()
    try:
        if db.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone():
            raise ValueError("An account with this email already exists.")

        # Make username unique by appending digits if needed
        base = username
        for i in range(1, 100):
            exists = db.execute(
                "SELECT id FROM users WHERE username=?", (username,)
            ).fetchone()
            if not exists:
                break
            username = f"{base}{i}"

        db.execute(
            "INSERT INTO users "
            "(full_name, email, username, password_hash, avatar_color) "
            "VALUES (?, ?, ?, ?, ?)",
            (full_name, email, username,
             hash_password(password), avatar_color),
        )
        db.commit()
        row  = db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        user = _safe(dict(row))
    finally:
        db.close()

    token = create_access_token({
        "sub": email, "name": full_name, "role": "user"
    })
    return {"access_token": token, "user": user}


def login_user_by_email(email: str, password: str) -> dict:
    """Login with email + password. Returns ``{access_token, user}``."""
    email = email.strip().lower()
    db    = _conn()
    try:
        row = db.execute(
            "SELECT * FROM users WHERE email=? AND is_active=1", (email,)
        ).fetchone()
    finally:
        db.close()

    if not row or not verify_password(password, row["password_hash"]):
        raise ValueError("Invalid email or password.")

    user  = _safe(dict(row))
    token = create_access_token({
        "sub": email, "name": row["full_name"], "role": "user"
    })
    return {"access_token": token, "user": user}


def get_user_by_email(email: str) -> Optional[dict]:
    email = email.strip().lower()
    db    = _conn()
    try:
        row = db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        return _safe(dict(row)) if row else None
    finally:
        db.close()


def _safe(row: dict) -> dict:
    """Remove sensitive fields before returning user data."""
    return {k: v for k, v in row.items() if k != "password_hash"}


# ─── Backward-compat stubs (keeps old imports from breaking) ─
def register_user(username: str, password: str) -> dict:
    return signup_user(username, f"{username}@jarvis.local", password)


def login_user(username: str, password: str, totp_code: str = "") -> str:
    result = login_user_by_email(f"{username}@jarvis.local", password)
    return result["access_token"]
