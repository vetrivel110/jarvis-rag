# System architecture

JARVIS is a modular Python portfolio application for retrieval-augmented question answering. It runs as a local Streamlit application or as a FastAPI application with an HTML client. The two interfaces are alternative processes, not a distributed production deployment.

## Components and trust boundaries

```mermaid
flowchart LR
  subgraph Browser[Browser]
    UI[HTML client and HUD]
    ST[Streamlit UI]
  end
  subgraph Host[Local application host]
    API[FastAPI / JWT boundary]
    AUTH[(SQLite accounts / bcrypt hashes)]
    SESSION[Per-user Brain / bounded history]
    SB[Per-browser-session Brain]
    RAG[Shared RAG engine]
    BM[In-memory BM25 index]
    DB[(Persistent Chroma vectors)]
    FILE[PDF and TXT loaders]
    SPLIT[500-character chunks / 50 overlap]
    EMB[MiniLM embeddings / CPU]
    LOCAL[Ollama local inference]
  end
  CLOUD[Groq API / optional external inference]
  UI --> API
  API --> AUTH
  API --> SESSION
  ST --> SB
  SESSION --> RAG
  SB --> RAG
  FILE --> SPLIT --> EMB --> DB
  SPLIT -. rebuild from stored text .-> BM
  RAG --> DB
  RAG --> BM
  SESSION --> CLOUD
  SESSION --> LOCAL
  SB --> CLOUD
  SB --> LOCAL
```

The diagram shows logical components. Streamlit and FastAPI each create their own RAG instance if both are launched. Use one interface at a time when modifying the index; the API lock does not coordinate separate processes.

## Retrieval and generation

```mermaid
sequenceDiagram
  actor User
  participant API as API / session Brain
  participant RAG as RAG engine
  participant V as Chroma
  participant B as BM25
  participant R as Cross-encoder
  participant L as Groq or Ollama
  User->>API: Authenticated question
  API->>RAG: retrieve(question, k=5)
  RAG->>V: Semantic top 20
  V-->>RAG: Candidate text
  RAG->>B: Keyword top 20
  B-->>RAG: Positive-score candidates
  Note over RAG: Reciprocal rank fusion (constant 60)
  RAG->>R: Score question / candidate pairs
  R-->>RAG: Top 5 chunks
  RAG-->>API: Retrieved context
  API->>L: System rules + context + history + question
  L-->>API: Answer
  API-->>User: Answer
```

Steps run sequentially. BM25 uses lowercase whitespace tokens. RRF sums `1 / (60 + rank)` across the two result lists, using text as the deduplication key. The cross-encoder is `cross-encoder/ms-marco-MiniLM-L-6-v2`. Without BM25, retrieval uses vector candidates; without the reranker, it retains the fused order. `RAG_RERANKER_ENABLED=false` disables reranking explicitly.

Groq receives up to 20 prior conversation messages. The Ollama prompt uses the last six history messages and truncates retrieved context to 500 characters. These paths can produce different answer quality; compare them independently in evaluation.

## Ingestion and persistence

1. The API accepts existing `.txt` or `.pdf` paths only inside `data/uploads/` or `examples/documents/`, resolved before validation. Streamlit accepts uploads with a 10 MiB limit and strips directory components from filenames.
2. Load text using `TextLoader` or `PyPDFLoader`; scanned PDFs require OCR outside this application.
3. Split text into 500-character chunks with 50-character overlap, retaining source metadata.
4. Embed with normalized CPU MiniLM vectors and insert into Chroma's `jarvis_memory` collection.
5. On replacement, add new chunks before deleting old chunks, then rebuild BM25. A parse or embedding failure therefore does not first erase the old document.

Replacement is not transactional: interruption between insert and delete can leave duplicates. BM25 is rebuilt from all stored chunks, so startup and updates scale with corpus size. A large or multi-user corpus needs a different indexing strategy.

| State | Location | Lifetime / boundary |
|---|---|---|
| Document text and vectors | `data/vectordb/` | Persistent, shared demo knowledge base |
| Original uploads | `data/uploads/` | Persistent until operator removes them |
| Account records and password hashes | `data/users.db` | Persistent SQLite database |
| API conversations | In-process per account | Last 20 messages; at most 128 cached accounts; restart/eviction clears them |
| Streamlit conversation | Browser session state | Per Streamlit session; no authentication |
| Logs | `logs/` | Local files, excluded from Git |
| Provider credentials | Environment / `.env.local` | Local only; never browser code |

## Engineering decisions

| Decision | Benefit | Cost / limitation |
|---|---|---|
| Hybrid retrieval and reranking | Combines exact terms with semantic similarity | Additional model memory and latency; gains must be measured |
| Chroma and SQLite | Simple local setup and inspectable persistence | No tenant-level document isolation or distributed coordination |
| Groq with local Ollama option | Cloud and local inference paths | Groq sends selected context and conversation data off-device |
| Per-user conversation state | Prevents cross-account chat-history reuse | Ephemeral, process-local, not a scalable session service |
| Serialize API model/index access | Predictable index mutation and chat state | One request can block others; unsuitable for high throughput |
| Explicit degradation | Health and readiness reveal initialization state | Readiness does not prove upstream model availability |
| Offline regression tests | Repeatable checks without keys or model downloads | Mocked tests cannot measure real retrieval or answer quality |

## Scope and next steps

The core RAG path does not call the desktop action utility. `agent.py` is a separate experimental LiveKit/Google voice demo and does not attach `Brain` or `RAGEngine`. CLI text and voice entry points create a Brain without attaching RAG.

Before a production service: add document access controls, source/page citations in responses, per-tenant stores, rate limits, quotas, background ingestion, request timeouts, persistent session management, metrics and tracing, dependency locking, managed secrets, and deployment-specific security review. Prompt instructions reduce accidental instruction following but do not establish a prompt-injection security boundary.
