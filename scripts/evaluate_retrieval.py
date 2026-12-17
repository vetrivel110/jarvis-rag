"""Evaluate retrieval on synthetic data in an isolated temporary Chroma directory."""
import json
import os
import statistics
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    os.environ["JARVIS_LOAD_ENV"] = "false"
    cases = json.loads((ROOT / "examples/evaluation.json").read_text())
    with tempfile.TemporaryDirectory(prefix="jarvis-eval-") as directory:
        os.environ["CHROMA_PERSIST_DIR"] = directory
        from memory.rag import RAGEngine
        rag = RAGEngine()
        rag.ingest_file(str(ROOT / "examples/documents/property_operations.txt"))
        results, times = [], []
        for case in cases:
            if not case["answerable"]:
                continue
            started = time.perf_counter()
            chunks = rag.retrieve(case["question"], k=3)
            times.append((time.perf_counter() - started) * 1000)
            rank = next((i for i, text in enumerate(chunks, 1) if case["expected_text"].lower() in text.lower()), None)
            results.append({"id": case["id"], "hit_at_3": rank is not None, "reciprocal_rank": 1 / rank if rank else 0})
        print(json.dumps({"dataset": "synthetic property operations; four answerable cases",
                          "hit_rate_at_3": statistics.mean(r["hit_at_3"] for r in results),
                          "mrr_at_3": statistics.mean(r["reciprocal_rank"] for r in results),
                          "median_retrieval_ms": statistics.median(times),
                          "reranker_enabled": rag.reranker is not None,
                          "cases": results}, indent=2))
        # Release Chroma's Windows file handles before TemporaryDirectory cleanup.
        if os.name == "nt":
            from chromadb.api.client import SharedSystemClient
            for system in list(SharedSystemClient._identifier_to_system.values()):
                system.stop()
            SharedSystemClient.clear_system_cache()


if __name__ == "__main__":
    main()
