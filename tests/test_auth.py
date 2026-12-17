from datetime import timedelta

import pytest
from auth import security


@pytest.fixture(autouse=True)
def private_db(tmp_path, monkeypatch):
    monkeypatch.setattr(security, "DB_PATH", tmp_path / "users.db")
    security.init_db()


def test_signup_login_and_safe_profile():
    result = security.signup_user("Demo User", "DEMO@example.test", "a-long-demo-password")
    assert "password_hash" not in result["user"]
    assert security.decode_token(result["access_token"])["sub"] == "demo@example.test"
    assert security.login_user_by_email("demo@example.test", "a-long-demo-password")["user"]["email"] == "demo@example.test"
    with pytest.raises(ValueError):
        security.login_user_by_email("demo@example.test", "wrong-password")


def test_expired_and_tampered_tokens_rejected():
    expired = security.create_access_token({"sub": "demo@example.test"}, timedelta(seconds=-5))
    assert security.decode_token(expired) is None
    token = security.create_access_token({"sub": "demo@example.test"})
    header, payload, signature = token.split(".")
    replacement = ("A" if signature[0] != "A" else "B") + signature[1:]
    assert security.decode_token(".".join([header, payload, replacement])) is None


def test_weak_signing_key_rejected(monkeypatch):
    monkeypatch.setattr(security, "SECRET_KEY", "short")
    with pytest.raises(RuntimeError):
        security.init_db()


def test_unicode_password_limit_is_in_bytes():
    with pytest.raises(ValueError, match="72 UTF-8 bytes"):
        security.hash_password("界" * 25)
    hashed = security.hash_password("界" * 24)
    assert security.verify_password("界" * 24, hashed)
    assert not security.verify_password("界" * 25, hashed)


def test_short_password_and_duplicate_account_rejected():
    with pytest.raises(ValueError, match="12 characters"):
        security.signup_user("Demo", "demo@example.test", "short")
    security.signup_user("Demo", "demo@example.test", "a-long-demo-password")
    with pytest.raises(ValueError, match="already exists"):
        security.signup_user("Demo", "demo@example.test", "a-long-demo-password")
