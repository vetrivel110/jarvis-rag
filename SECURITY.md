# Security and data handling

This repository is a local portfolio prototype. Public source code is not a hosted public service.

## Repository protection

`.gitignore` excludes environment files, credentials, uploads, vector stores, account databases, logs, virtual environments, and local agent settings. `.env.example` contains blank credential fields. `scripts/check_secrets.py` inspects staged content for common token signatures, known local environment secret values, and prohibited private-file paths; CI runs the same check.

Pattern scanning is a safeguard, not proof that every possible credential or personal detail is absent. Review the staged diff before publication. If a real credential is ever committed, revoke it at its provider first, then remove it from history and investigate access. Deleting it in a later commit is insufficient.

## Application controls

- bcrypt password hashing, UTF-8 byte-length validation, expiring HS256 JWTs, and a required random signing key.
- Active-account checks on authenticated requests; all chat, ingestion, and RAG-stat endpoints require Bearer credentials.
- Separate API account conversations and Streamlit session conversations.
- API ingestion restricted to two local directories and PDF/TXT files, with a 10 MiB size limit.
- Loopback API default, explicit CORS origins, and generic inference failure messages.
- Document context is labeled untrusted in prompts; no automatic action execution from the RAG path.

## Known limits

The knowledge base is shared by all registered users. Streamlit has no login. Signup is open, there is no rate limiting, MFA, refresh-token rotation, token revocation list, or tenant isolation. Browser tokens use local storage. PDF processing has a file-size bound but no sandbox or execution deadline. In-memory locks do not coordinate multiple workers. Logs may include source paths and third-party exception details; keep them private. Prompt injection remains a model-level risk.

Use only synthetic or approved public documents for demonstrations. Do not upload customer records, identity documents, company-confidential material, or credentials. The job-description PDF used to guide portfolio preparation is not part of this repository or demo corpus.

## Reporting

For a non-sensitive bug, open a GitHub issue with a minimal synthetic reproduction. Do not put tokens, real documents, account data, or exploit details into a public issue. Use GitHub private vulnerability reporting if enabled; otherwise request a private contact channel from the maintainer without publishing sensitive details.
