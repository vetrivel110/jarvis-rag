# Recorded validation

Validation date: **17 December 2026**. Environment: Windows, Python **3.13.6**, existing project virtual environment. Exact direct application dependency versions are in `requirements.txt`; transitive packages are not fully locked.

| Check | Observed result | Scope |
|---|---|---|
| Offline regression suite | **28 passed** | Auth, API boundaries, conversation isolation, provider selection, retrieval ordering and replacement safety |
| Final JWT timestamp adjustment | **5 authentication tests passed**, no warnings | Timezone-aware token expiry and account handling |
| Python compilation | Passed | API, Streamlit entry point, application packages, scripts and tests |
| Installed dependency consistency | `pip check`: no broken requirements | Existing Windows environment; not a fresh-install guarantee |
| Publication scan | No credential matches in the staged snapshot | Common token patterns, exact local environment secret values, and prohibited private-file paths |
| Git exclusions | Verified | `.env.local`, runtime account database, logs and virtual environment ignored |

The first sandboxed regression attempt was blocked by Windows temporary-directory permissions. The successful run used normal filesystem access and temporary test databases; it did not use real accounts or provider keys.

## Real-model evaluation

The isolated retrieval experiment is provided in `scripts/evaluate_retrieval.py`. No real-model retrieval scores are claimed in this record yet. The initial offline attempt could not load the embedding model from cache. The experiment requires access to public model files on Hugging Face.

## Not validated by these results

- Hosted Groq generation or end-to-end answer quality.
- Local Ollama generation or comparative provider performance.
- Browser microphone permissions, desktop audio devices, or the standalone LiveKit agent.
- Fresh Linux installation, cloud deployment, load capacity, or security penetration testing.
- Production document authorization, adversarial prompt robustness, or statistically meaningful retrieval accuracy.

GitHub Actions is configured to validate Python 3.11 on Linux. Inspect the workflow run for the relevant commit before describing CI as passed. Deterministic local tests and CI do not replace a real-model smoke test with approved data.
