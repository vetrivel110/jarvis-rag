from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
import api
from auth import security


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(security, "DB_PATH", tmp_path / "users.db")
    security.init_db()
    api._sessions.clear()
    monkeypatch.setattr(api, "_brain", None)
    monkeypatch.setattr(api, "_rag", None)
    # Deliberately skip lifespan: deterministic tests must not load external models.
    return TestClient(api.app)


def auth(client, email="demo@example.test"):
    result = client.post("/auth/signup", json={"full_name": "Demo", "email": email, "password": "a-long-demo-password"})
    assert result.status_code == 200
    return {"Authorization": "Bearer " + result.json()["access_token"]}


@pytest.mark.parametrize("method,path,body", [
    ("post", "/chat", {"message": "hello"}),
    ("post", "/pip-chat", {"message": "hello"}),
    ("get", "/pip-rag-stats", None),
    ("post", "/rag/ingest?file_path=secret.txt", None),
    ("delete", "/chat/history", None),
])
def test_private_endpoints_require_auth(client, method, path, body):
    assert client.request(method, path, json=body).status_code == 401


def test_ready_reports_degraded_components(client):
    assert client.get("/health").status_code == 200
    assert client.get("/ready").status_code == 503


def test_unavailable_brain_returns_503(client):
    assert client.post("/chat", headers=auth(client), json={"message": "hello"}).status_code == 503


def test_ingestion_blocks_private_files_and_path_traversal(client):
    headers = auth(client)
    for path in [".env.local", "data/uploads/../../.env.local", "auth/security.py"]:
        assert client.post("/rag/ingest", params={"file_path": path}, headers=headers).status_code == 400


def test_ingestion_uses_shared_live_index(client, monkeypatch):
    seen = []
    monkeypatch.setattr(api, "_rag", SimpleNamespace(ingest_file=lambda path: seen.append(path) or 3))
    result = client.post("/rag/ingest", params={"file_path": "examples/documents/property_operations.txt"}, headers=auth(client))
    assert result.status_code == 200
    assert result.json()["chunks"] == 3
    assert len(seen) == 1


def test_users_have_separate_conversations(client, monkeypatch):
    class Session:
        def __init__(self):
            self.messages = []
        def think(self, message):
            self.messages.append(message)
            return "|".join(self.messages)
        def clear_history(self):
            self.messages.clear()
    monkeypatch.setattr(api, "_brain", SimpleNamespace(fork=Session))
    first, second = auth(client), auth(client, "other@example.test")
    client.post("/chat", headers=first, json={"message": "private-one"})
    reply = client.post("/pip-chat", headers=second, json={"message": "private-two"})
    assert reply.json()["response"] == "private-two"
    client.delete("/chat/history", headers=second)
    assert client.post("/chat", headers=first, json={"message": "again"}).json()["response"] == "private-one|again"


def test_blank_input_rejected(client):
    assert client.post("/chat", headers=auth(client), json={"message": "   "}).status_code == 422


def test_disabled_user_cannot_reuse_token(client):
    headers = auth(client)
    with security._conn() as conn:
        conn.execute("UPDATE users SET is_active=0")
    assert client.get("/auth/me", headers=headers).status_code == 401
