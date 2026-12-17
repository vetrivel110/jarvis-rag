from types import SimpleNamespace

import pytest
from memory import rag


def bare_engine():
    engine = rag.RAGEngine.__new__(rag.RAGEngine)
    engine.reranker = None
    return engine


def test_fusion_promotes_documents_found_by_both_retrievers():
    engine = bare_engine()
    result = engine._reciprocal_rank_fusion(["vector", "shared"], ["keyword", "shared"])
    assert result[0] == "shared"
    assert len(result) == 3


def test_reranker_controls_final_order():
    engine = bare_engine()
    engine.reranker = SimpleNamespace(predict=lambda pairs: [0.1, 0.9, 0.4])
    assert engine._rerank("query", ["a", "b", "c"], 2) == ["b", "c"]


def test_vector_fallback_and_empty_queries():
    engine = bare_engine()
    engine._vector_search = lambda query, k: ["a", "b", "c"]
    engine._bm25_search = lambda query, k: []
    assert engine.retrieve("query", 2) == ["a", "b"]
    assert engine.retrieve(" ") == []
    assert engine.retrieve("query", 0) == []


def test_failed_parse_does_not_delete_existing_document(monkeypatch, tmp_path):
    engine = bare_engine()
    engine._get_ids_for_source = lambda path: ["old"]
    deleted = []
    engine.vectordb = SimpleNamespace(_collection=SimpleNamespace(delete=lambda **kw: deleted.append(kw)))
    class BrokenLoader:
        def __init__(self, *args, **kwargs):
            pass
        def load(self):
            raise ValueError("invalid PDF")
    monkeypatch.setattr(rag, "PyPDFLoader", BrokenLoader)
    with pytest.raises(ValueError):
        engine.ingest_file(str(tmp_path / "broken.pdf"))
    assert deleted == []


def test_replacement_adds_before_deleting_and_rebuilds_index(tmp_path):
    engine = bare_engine()
    source = tmp_path / "source.txt"
    source.write_text("Synthetic content for a document.")
    events = []
    engine._get_ids_for_source = lambda path: ["old"]
    engine._rebuild_bm25 = lambda: events.append("rebuild")
    engine.vectordb = SimpleNamespace(
        add_documents=lambda docs: events.append("add"),
        _collection=SimpleNamespace(delete=lambda **kw: events.append("delete")))
    assert engine.ingest_file(str(source)) == 1
    assert events == ["add", "delete", "rebuild"]


def test_empty_document_does_not_replace(tmp_path):
    engine = bare_engine()
    engine._get_ids_for_source = lambda path: ["old"]
    source = tmp_path / "empty.txt"
    source.write_text("")
    with pytest.raises(ValueError, match="no extractable text"):
        engine.ingest_file(str(source))
