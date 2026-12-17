# Quality and evaluation

## Deterministic regressions

```shell
python -m pip install -r requirements-dev.txt
python -m pytest
```

Tests disable `.env.local` loading and model downloads. They use temporary account databases and fake inference clients. They cover password and token handling, authenticated routes, ingestion path restrictions, shared live-index updates, separate account conversations, bounded history, provider fallback, RRF ranking, reranking, and safe replacement ordering.

These are correctness regressions. They do not demonstrate model accuracy, resistance to adversarial prompting, real provider connectivity, voice compatibility, or multi-process safety.

## Retrieval experiment

```shell
python scripts/evaluate_retrieval.py
```

The script creates an isolated temporary Chroma database, ingests the synthetic property operations document, and measures four answerable questions at `k=3`. It does not read your `.env.local`, index your personal files, or invoke a hosted LLM. The first run downloads embedding and reranker weights unless already cached.

Reported metrics:

- **Hit rate@3:** fraction of questions whose expected evidence phrase occurs in at least one top-three chunk.
- **MRR@3:** mean reciprocal rank of the first chunk containing that phrase; zero for a miss.
- **Median retrieval latency:** wall-clock retrieval time, excluding model startup and ingestion; cache warmup and hardware affect it.

Compare with `RAG_RERANKER_ENABLED=false` to measure the hybrid pipeline without the cross-encoder. Record model IDs, dependency versions, operating system, CPU/GPU, corpus size, chunk settings, and query set before comparing results. The tiny phrase-based fixture is a smoke test, not a general retrieval benchmark.

## Manual answer-quality checks

Use the same fixture through the application, then review the unanswered-price case in `examples/evaluation.json`. A suitable answer acknowledges that the document does not provide a price. Retrieval has no calibrated relevance threshold, so it can still retrieve unrelated chunks.

For each answer, record whether factual claims are supported, whether unsupported questions are handled honestly, whether instructions embedded in a test document are ignored, and end-to-end latency. Do not report a numerical accuracy score without reviewed labels and recorded outputs. The application currently returns text without structured source/page citations.

## Release evidence

Local results and exact validation scope are recorded in [VALIDATION.md](VALIDATION.md). GitHub Actions runs credential checks, compilation, and deterministic tests on pushes and pull requests. A workflow file alone is not evidence of a passing CI run; verify the Actions result for the release commit.
