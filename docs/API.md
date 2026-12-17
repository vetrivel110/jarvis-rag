# API guide

Start from the repository root:

```shell
python -m uvicorn api:app --host 127.0.0.1 --port 8002
```

Open `http://localhost:8002` for the HTML interface or `http://localhost:8002/docs` for the live OpenAPI contract. The API uses JSON signup/login and HTTP Bearer authentication, not OAuth's password-form flow.

## Quick walkthrough (PowerShell)

```powershell
$base = 'http://localhost:8002'
$account = @{ full_name='Demo Reviewer'; email='reviewer@example.test'; password='use-a-unique-local-password' } | ConvertTo-Json
$session = Invoke-RestMethod "$base/auth/signup" -Method Post -ContentType 'application/json' -Body $account
$headers = @{ Authorization = "Bearer $($session.access_token)" }
Invoke-RestMethod "$base/rag/ingest?file_path=examples/documents/property_operations.txt" -Method Post -Headers $headers
$question = @{ message='How quickly is a routine plumbing ticket acknowledged?' } | ConvertTo-Json
Invoke-RestMethod "$base/chat" -Method Post -Headers $headers -ContentType 'application/json' -Body $question
```

The sample password is an illustrative local-demo value; choose your own. If the account already exists, use `/auth/login` with email and password.

| Method | Endpoint | Auth | Purpose |
|---|---|---|---|
| POST | `/auth/signup` | No | Create account; name, email, password (12 characters minimum, 72 UTF-8 bytes maximum) |
| POST | `/auth/login` | No | Return access token and safe user profile |
| GET | `/auth/me` | Bearer | Current active account |
| POST | `/chat` | Bearer | `{"message":"..."}`; response and user |
| DELETE | `/chat/history` | Bearer | Clear only this account's in-memory history |
| POST | `/rag/ingest?file_path=...` | Bearer | Index an operator-provided local PDF/TXT; not a multipart upload |
| POST | `/pip-chat` | Bearer | HUD chat, with the same account conversation |
| GET | `/pip-rag-stats` | Bearer | Chunk count from the live RAG instance |
| GET | `/health` | No | Process liveness and component initialization flags |
| GET | `/ready` | No | 200 when Brain and RAG initialized, otherwise 503 |
| GET | `/hud` | No | HUD page; requests still require a signed-in browser |

Authenticate in the main page before opening `/hud` on the same origin. Tokens are currently stored in browser local storage. A production frontend should consider secure HttpOnly cookie sessions and CSRF controls appropriate to that design.

Expected errors: `400` invalid document or signup input, `401` missing/invalid credentials, `413` document over 10 MiB, `422` schema validation, `502` inference failure, and `503` unavailable components. Questions must contain non-whitespace text and be at most 8,000 characters.

All registered accounts share one document collection. Authentication isolates chat histories, not document access. Run this as a trusted local demonstration, not a public document service.
