"""JARVIS local-first API. Run: python -m uvicorn api:app --port 8002."""
import asyncio
import os
from collections import OrderedDict
from contextlib import asynccontextmanager
from pathlib import Path
from threading import RLock
from typing import Optional

from utils.config import ROOT, load_settings
load_settings()

from fastapi import Depends, FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from auth.security import decode_token, get_user_by_email, init_db, login_user_by_email, signup_user
from brain.llm import Brain
from utils.logger import get_logger

logger = get_logger("API")
STATIC = ROOT / "static"
_brain: Optional[Brain] = None
_rag = None
_sessions = OrderedDict()
_session_lock = RLock()
_rag_lock = RLock()
MAX_SESSIONS = 128


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _brain, _rag
    init_db()
    _sessions.clear()

    def load():
        global _brain, _rag
        _brain, _rag = None, None
        try:
            _brain = Brain()
            from memory.rag import RAGEngine
            _rag = RAGEngine()
            _brain.attach_rag(_rag)
        except Exception as exc:
            logger.error("Startup model initialization failed (%s)", type(exc).__name__)

    await asyncio.to_thread(load)
    yield
    _sessions.clear()
    _brain, _rag = None, None


app = FastAPI(title="JARVIS API", version="3.1.0", lifespan=lifespan,
              description="Hybrid document retrieval with local storage and optional cloud inference.")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[s.strip() for s in os.getenv("CORS_ORIGINS", "http://localhost:8002,http://127.0.0.1:8002").split(",") if s.strip() and s.strip() != "*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
bearer = HTTPBearer(auto_error=False)


def get_current_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer)) -> dict:
    payload = decode_token(credentials.credentials) if credentials else None
    user = get_user_by_email(payload["sub"]) if payload and payload.get("sub") else None
    if not user or not user.get("is_active"):
        raise HTTPException(401, "Invalid or expired credentials", headers={"WWW-Authenticate": "Bearer"})
    return {**user, "sub": user["email"]}


def get_brain(user: dict) -> Brain:
    if _brain is None:
        raise HTTPException(503, "Model client is unavailable. Check server configuration.")
    with _session_lock:
        key = user["sub"]
        if key not in _sessions:
            if len(_sessions) >= MAX_SESSIONS:
                _sessions.popitem(last=False)
            _sessions[key] = _brain.fork()
        _sessions.move_to_end(key)
        return _sessions[key]


class SignupRequest(BaseModel):
    full_name: str = Field(min_length=1, max_length=120)
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=12, max_length=72)


class LoginRequest(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(max_length=72)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000, pattern=r"\S")


class ChatResponse(BaseModel):
    response: str
    user: str


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC / "index.html")


@app.post("/auth/signup", tags=["Auth"])
def signup(req: SignupRequest):
    try:
        return signup_user(req.full_name, req.email, req.password)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.post("/auth/login", tags=["Auth"])
def login(req: LoginRequest):
    try:
        return login_user_by_email(req.email, req.password)
    except ValueError as exc:
        raise HTTPException(401, "Invalid email or password") from exc


@app.get("/auth/me", tags=["Auth"])
def me(user: dict = Depends(get_current_user)):
    return {k: v for k, v in user.items() if k != "sub"}


@app.post("/chat", response_model=ChatResponse, tags=["Chat"])
def chat(req: ChatRequest, user: dict = Depends(get_current_user)):
    brain = get_brain(user)
    try:
        with _rag_lock:
            answer = brain.think(req.message)
        if answer.startswith("Error:"):
            raise HTTPException(502, answer)
        logger.info("Chat request completed")
        return ChatResponse(response=answer, user=user["sub"])
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Chat request failed (%s)", type(exc).__name__)
        raise HTTPException(502, "Model request failed. Try again later.") from exc


@app.delete("/chat/history", tags=["Chat"])
def clear_history(user: dict = Depends(get_current_user)):
    get_brain(user).clear_history()
    return {"message": "History cleared."}


def resolve_ingest_path(file_path: str) -> Path:
    candidate = Path(file_path)
    path = (ROOT / candidate).resolve() if not candidate.is_absolute() else candidate.resolve()
    allowed = [(ROOT / "data/uploads").resolve(), (ROOT / "examples/documents").resolve()]
    if not any(path.is_relative_to(base) for base in allowed):
        raise HTTPException(400, "Use a file inside data/uploads or examples/documents.")
    if path.suffix.lower() not in {".pdf", ".txt"} or not path.is_file():
        raise HTTPException(400, "Provide an existing PDF or TXT document.")
    if path.stat().st_size > 10 * 1024 * 1024:
        raise HTTPException(413, "Document exceeds the 10 MiB limit.")
    return path


@app.post("/rag/ingest", tags=["RAG"])
def ingest_document(file_path: str, user: dict = Depends(get_current_user)):
    """Index an operator-provided local file in the shared demo knowledge base."""
    path = resolve_ingest_path(file_path)
    if _rag is None:
        raise HTTPException(503, "Retrieval engine is unavailable.")
    try:
        with _rag_lock:
            chunks = _rag.ingest_file(str(path))
        return {"chunks": chunks, "source": path.name}
    except Exception as exc:
        logger.error("Ingestion failed (%s)", type(exc).__name__)
        raise HTTPException(400, "Could not index document. Check its text content and format.") from exc


@app.post("/pip-chat", tags=["Chat"])
def pip_chat(req: ChatRequest, user: dict = Depends(get_current_user)):
    return {"response": chat(req, user).response}


@app.get("/pip-rag-stats", tags=["System"])
def pip_rag_stats(user: dict = Depends(get_current_user)):
    if _rag is None:
        raise HTTPException(503, "Retrieval engine is unavailable.")
    with _rag_lock:
        return {"chunks": _rag.collection_size()}


@app.get("/hud", include_in_schema=False)
def hud():
    return FileResponse(STATIC / "hud.html")


@app.get("/voice-input-component", include_in_schema=False)
def voice_component():
    return FileResponse(STATIC / "voice_input.html")


@app.get("/health", tags=["System"])
def health():
    return {"status": "online", "brain": _brain is not None, "rag": _rag is not None}


@app.get("/ready", tags=["System"])
def ready(response: Response):
    loaded = _brain is not None and _rag is not None
    response.status_code = 200 if loaded else 503
    return {"ready": loaded, "scope": "component initialization; not a live model probe"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api:app", host=os.getenv("APP_HOST", "127.0.0.1"), port=int(os.getenv("APP_PORT", "8002")))
