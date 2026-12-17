# Contributing

Use Python 3.11 or newer and a virtual environment. Install `requirements-dev.txt`, create local settings with `python scripts/init_env.py`, and run `python -m pytest` before submitting a change.

Keep fixes focused. Explain the observed problem, resulting behavior, and validation in your pull request. Add regression cases for changes to authentication, ingestion, retrieval, or session handling. Use synthetic fixtures; never submit private logs, documents, API keys, or database files.

For retrieval changes, record the corpus, model IDs, parameters, and evaluation method. Describe tradeoffs and unsupported cases rather than claiming universal accuracy improvements. Update architecture and API docs when interfaces or data boundaries change.

Before committing, stage the intended files and run `python scripts/check_secrets.py`. Optional voice paths should remain optional so a text-only RAG setup does not require audio drivers.
