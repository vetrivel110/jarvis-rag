# Operations and release guide

## Local setup

Run all commands from the repository root. Use a virtual environment and install `requirements.txt`; optional microphone/LiveKit dependencies are in `requirements-voice.txt`. `python scripts/init_env.py` creates `.env.local` only if it does not already exist and generates a random signing key.

Environment variables take precedence over `.env.local`. Set `JARVIS_LOAD_ENV=false` for tests or managed deployments. The API refuses a missing, short, or known default signing key. Existing local configurations are never silently rewritten.

The default API binds to loopback at port 8002. The Streamlit application is an unauthenticated local tool; start it with `--server.address 127.0.0.1`. Do not expose either service directly to the internet.

## Startup checks

1. Check `/health` for liveness and `/ready` for initialized Brain and RAG components.
2. Sign up or log in; send a short question to verify the actual inference provider.
3. Index the synthetic document and ask the maintenance question to verify retrieval.
4. Confirm the selected backend and reranker state. Model downloads can make the first startup slow.

`/ready` does not call the provider; a loaded model client can still fail because a key is invalid, a quota is exceeded, a model is unavailable, or Ollama is stopped.

## Troubleshooting

| Symptom | Check / action |
|---|---|
| Startup rejects `SECRET_KEY` | Generate a random value of at least 32 characters; never paste it into an issue |
| Groq request fails | Check the configured model in the provider's model catalog, network access, account quota, and private key |
| Ollama connection refused | Start Ollama and pull the model named by `OLLAMA_MODEL` |
| RAG unavailable | Check model cache/download access, dependencies, disk permissions, and embedding model configuration |
| Empty PDF | Use a text-based PDF or perform OCR before ingestion |
| HUD says sign in | Sign in to `/` using the same hostname and port as `/hud` |
| Documents appear stale | Use one indexing process; restart the other interface to rebuild its BM25 index |
| Speech unavailable | Check browser microphone support/permissions; desktop voice requires optional packages and device drivers |

## Data lifecycle

Local `data/` contains uploads, vector content, and accounts. Back it up only to an approved private destination while the application is stopped. Deleting a source from the index does not necessarily delete its original file; verify both locations. Clearing a conversation does not remove indexed documents. Logs are local, excluded from Git, and require manual retention management.

Groq mode sends selected document chunks, the current question, and recent chat history to the provider. Local Ollama inference avoids that inference transfer, but initial model downloads and optional speech services can still require networking.

## Release checklist

- Review the diff and run `python -m pytest`.
- Stage an explicit set of source files; run `python scripts/check_secrets.py` before committing.
- Verify `git status --short` contains no `.env.local`, logs, uploads, databases, or virtual environments.
- Update validation evidence and setup docs when behavior changes.
- Push and inspect the GitHub Actions result for that commit.
- Smoke-test a fresh checkout with synthetic data before any hosted release.

Rollback a local release by stopping it and deploying a prior verified commit in a separate checkout with a compatible private data backup. Do not reset or delete the live data directory as a code rollback.

## Production gap

There is no cloud deployment, SLA, alerting platform, automated backup, distributed queue, or production incident history claimed by this repository. A hosted release needs TLS, rate limiting, secret management, document authorization, resource quotas, abuse controls, structured metrics, dependency vulnerability review, and a measured load profile. The existing health routes and CI are foundations for that work.
