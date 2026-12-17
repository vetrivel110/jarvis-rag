"""PDF/TXT ingestion with Chroma, BM25 rank fusion, and optional cross-encoder reranking."""
import os
import warnings
from pathlib import Path

os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
warnings.filterwarnings("ignore", message=".*torchvision.*")
warnings.filterwarnings("ignore", message=".*Accessing.*__path__.*")

from utils.config import load_settings

load_settings()

from typing import List, Dict, Tuple
from langchain_community.document_loaders import TextLoader, PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from utils.logger import get_logger

logger = get_logger("RAG")


# ---------------------------------------------------------------------------
# Lazy-load optional components so the app still works if not installed
# ---------------------------------------------------------------------------

def _load_bm25():
    """Load BM25 retriever (requires rank_bm25)."""
    try:
        from rank_bm25 import BM25Okapi
        return BM25Okapi
    except ImportError:
        logger.warning("rank_bm25 not installed. BM25 disabled. Run: pip install rank-bm25")
        return None


def _load_reranker():
    """Load cross-encoder reranker (requires sentence-transformers)."""
    try:
        from sentence_transformers import CrossEncoder
        model = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
        logger.info("Reranker loaded: cross-encoder/ms-marco-MiniLM-L-6-v2")
        return model
    except Exception as e:
        logger.warning(f"Reranker not available: {e}. Falling back to vector-only retrieval.")
        return None


class RAGEngine:
    def __init__(self):
        persist_dir = os.getenv("CHROMA_PERSIST_DIR", "./data/vectordb")
        embedding_model = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
        os.makedirs(persist_dir, exist_ok=True)

        # --- Embeddings + Vector DB ---
        logger.info(f"Loading embedding model: {embedding_model}")
        self.embeddings = HuggingFaceEmbeddings(
            model_name=embedding_model,
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )
        self.vectordb = Chroma(
            persist_directory=persist_dir,
            embedding_function=self.embeddings,
            collection_name="jarvis_memory",
        )

        # --- BM25 index (rebuilt from current chunks on startup) ---
        self.BM25Class = _load_bm25()
        self._bm25_index = None      # BM25Okapi instance
        self._bm25_corpus = []       # list of tokenized chunk strings
        self._bm25_docs = []         # list of raw page_content strings (for mapping)
        self._rebuild_bm25()

        # --- Cross-encoder reranker ---
        self.reranker = (_load_reranker() if os.getenv("RAG_RERANKER_ENABLED", "true").lower() == "true" else None)

        logger.info(
            f"RAG Engine ready | persist={persist_dir} | "
            f"BM25={'on' if self._bm25_index else 'off'} | "
            f"Reranker={'on' if self.reranker else 'off'}"
        )

    # ------------------------------------------------------------------
    # BM25 helpers
    # ------------------------------------------------------------------

    def _rebuild_bm25(self):
        """Rebuild the in-memory BM25 index from all chunks in ChromaDB."""
        if not self.BM25Class:
            return
        try:
            result = self.vectordb._collection.get(include=["documents"])
            docs = result.get("documents") or []
            if not docs:
                self._bm25_index = None
                self._bm25_corpus = []
                self._bm25_docs = []
                return
            self._bm25_docs = docs
            self._bm25_corpus = [d.lower().split() for d in docs]
            self._bm25_index = self.BM25Class(self._bm25_corpus)
            logger.info(f"BM25 index rebuilt with {len(docs)} chunks.")
        except Exception as e:
            logger.warning(f"BM25 rebuild failed: {e}")
            self._bm25_index = None

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _get_ids_for_source(self, source_path: str) -> List[str]:
        """Return Chroma document IDs whose metadata['source'] matches source_path."""
        try:
            result = self.vectordb._collection.get(
                where={"source": source_path}
            )
            return result.get("ids", [])
        except Exception as e:
            logger.warning(f"Could not fetch IDs for source '{source_path}': {e}")
            return []

    # ------------------------------------------------------------------
    # Public API - Ingestion
    # ------------------------------------------------------------------

    def ingest_file(self, file_path: str, replace: bool = True) -> int:
        """
        Ingest a file into the vector DB.

        Args:
            file_path: Absolute or relative path to .txt / .pdf file.
            replace:   If True, delete stale chunks before adding new ones.

        Returns:
            Number of new chunks added.
        """
        logger.info(f"Ingesting: {file_path} (replace={replace})")
        abs_path = str(Path(file_path).resolve())

        if Path(file_path).suffix.lower() not in {".pdf", ".txt"}:
            raise ValueError("Only PDF and UTF-8 TXT documents are supported.")
        old_ids = self._get_ids_for_source(abs_path) if replace else []

        loader = (
            PyPDFLoader(file_path)
            if file_path.lower().endswith(".pdf")
            else TextLoader(file_path, encoding="utf-8")
        )
        docs = loader.load()

        for doc in docs:
            doc.metadata["source"] = abs_path

        splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
        chunks = splitter.split_documents(docs)
        if not chunks:
            raise ValueError("Document contains no extractable text; scanned PDFs need OCR first.")
        self.vectordb.add_documents(chunks)
        if old_ids:
            self.vectordb._collection.delete(ids=old_ids)
        logger.info(f"Ingested {len(chunks)} chunks from {file_path}")

        # Rebuild BM25 with new chunks
        self._rebuild_bm25()
        return len(chunks)

    def ingest_directory(self, dir_path: str) -> int:
        """Ingest all .txt / .pdf files in a directory."""
        total = 0
        for fname in os.listdir(dir_path):
            fpath = os.path.join(dir_path, fname)
            if fname.lower().endswith((".txt", ".pdf")):
                total += self.ingest_file(fpath)
        return total

    def delete_file(self, file_path: str) -> int:
        """Remove all chunks for a specific file. Returns number of chunks deleted."""
        abs_path = str(Path(file_path).resolve())
        old_ids = self._get_ids_for_source(abs_path)
        if old_ids:
            self.vectordb._collection.delete(ids=old_ids)
            logger.info(f"Deleted {len(old_ids)} chunks for '{file_path}'")
        self._rebuild_bm25()
        return len(old_ids)

    def reset(self) -> None:
        """Delete ALL chunks from the knowledge base (full reset)."""
        try:
            all_ids = self.vectordb._collection.get()["ids"]
            if all_ids:
                self.vectordb._collection.delete(ids=all_ids)
                logger.info(f"Knowledge base reset — removed {len(all_ids)} chunks.")
            else:
                logger.info("Knowledge base already empty.")
            self._rebuild_bm25()
        except Exception as e:
            logger.error(f"Reset failed: {e}")
            raise

    # ------------------------------------------------------------------
    # Retrieval: Hybrid Search + Reranking
    # ------------------------------------------------------------------

    def _bm25_search(self, query: str, k: int) -> List[str]:
        """Return top-k chunks from BM25 keyword search."""
        if not self._bm25_index or not self._bm25_docs:
            return []
        tokenized_query = query.lower().split()
        scores = self._bm25_index.get_scores(tokenized_query)
        # Get top-k indices sorted by score descending
        top_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:k]
        return [self._bm25_docs[i] for i in top_indices if scores[i] > 0]

    def _vector_search(self, query: str, k: int) -> List[str]:
        """Return top-k chunks from ChromaDB vector similarity search."""
        results = self.vectordb.similarity_search(query, k=k)
        return [doc.page_content for doc in results]

    def _reciprocal_rank_fusion(
        self, vector_results: List[str], bm25_results: List[str], k_rrf: int = 60
    ) -> List[str]:
        """
        Merge two ranked lists using Reciprocal Rank Fusion (RRF).
        RRF score = sum(1 / (k_rrf + rank)) across all lists.
        Higher score = better combined rank.
        """
        scores: Dict[str, float] = {}

        for rank, chunk in enumerate(vector_results, start=1):
            scores[chunk] = scores.get(chunk, 0.0) + 1.0 / (k_rrf + rank)

        for rank, chunk in enumerate(bm25_results, start=1):
            scores[chunk] = scores.get(chunk, 0.0) + 1.0 / (k_rrf + rank)

        # Sort by combined RRF score descending
        merged = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        return [chunk for chunk, _ in merged]

    def _rerank(self, query: str, candidates: List[str], top_k: int) -> List[str]:
        """
        Use cross-encoder to rerank candidates and return the true top_k.
        Cross-encoder reads (query, chunk) pairs and scores relevance directly.
        """
        if not self.reranker or not candidates:
            return candidates[:top_k]

        pairs = [[query, chunk] for chunk in candidates]
        scores = self.reranker.predict(pairs)
        # Sort by cross-encoder score descending
        ranked = sorted(zip(scores, candidates), key=lambda x: x[0], reverse=True)
        logger.info(f"Reranker: {len(candidates)} candidates → top {top_k}")
        return [chunk for _, chunk in ranked[:top_k]]

    def retrieve(self, query: str, k: int = 5) -> List[str]:
        """
        Full retrieval pipeline:
          1. Vector search  → top (k * 4) candidates
          2. BM25 search    → top (k * 4) candidates
          3. Hybrid merge   → Reciprocal Rank Fusion
          4. Reranking      → Cross-encoder picks true top-k

        Falls back gracefully if BM25 or reranker is not available.
        """
        if not query.strip() or k <= 0:
            return []
        fetch_k = k * 4  # Fetch more candidates for reranker to pick from

        vector_results = self._vector_search(query, k=fetch_k)
        bm25_results = self._bm25_search(query, k=fetch_k)

        if bm25_results:
            # Hybrid: merge both lists
            candidates = self._reciprocal_rank_fusion(vector_results, bm25_results)
            logger.info(
                f"Hybrid search: {len(vector_results)} vector + "
                f"{len(bm25_results)} BM25 → {len(candidates)} merged"
            )
        else:
            # BM25 unavailable: fall back to vector-only
            candidates = vector_results
            logger.info(f"Vector-only search: {len(candidates)} candidates")

        # Rerank and return top-k
        final = self._rerank(query, candidates, top_k=k)
        logger.info(f"Final retrieved chunks: {len(final)}")
        return final

    # ------------------------------------------------------------------
    # Utility
    # ------------------------------------------------------------------

    def list_sources(self) -> List[str]:
        """Return the unique file sources currently indexed in the vector DB."""
        try:
            result = self.vectordb._collection.get(include=["metadatas"])
            sources = set()
            for meta in result.get("metadatas", []):
                if meta and "source" in meta:
                    sources.add(meta["source"])
            return sorted(sources)
        except Exception as e:
            logger.warning(f"Could not list sources: {e}")
            return []

    def collection_size(self) -> int:
        """Total number of chunks in the vector DB."""
        return self.vectordb._collection.count()
