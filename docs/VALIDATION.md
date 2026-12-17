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
| GitHub Actions / Python 3.11 on Linux | **Passed** for commit `51cb569` | [Hosted quality-check run](https://github.com/vetrivel110/jarvis-rag/actions/runs/50114069590): credential scan, installation, compilation, and regression suite |

The first sandboxed regression attempt was blocked by Windows temporary-directory permissions. The successful run used normal filesystem access and temporary test databases; it did not use real accounts or provider keys.

## Real-model evaluation

The isolated retrieval experiment is provided in `scripts/evaluate_retrieval.py`. No real-model retrieval scores are claimed in this record yet. The initial offline attempt could not load the embedding model from cache. A network-enabled retry stalled during model loading/download and was stopped without producing scores. The experiment requires access to public model files on Hugging Face.

## Not validated by these results

- Hosted Groq generation or end-to-end answer quality.
- Local Ollama generation or comparative provider performance.
- Browser microphone permissions, desktop audio devices, or the standalone LiveKit agent.
- Full interactive application startup on Linux, cloud deployment, load capacity, or security penetration testing.
- Production document authorization, adversarial prompt robustness, or statistically meaningful retrieval accuracy.

GitHub Actions installed dependencies and passed the configured checks on Python 3.11/Linux for the linked commit. Inspect the workflow run for subsequent commits rather than assuming the same result. Deterministic local tests and CI do not replace a real-model smoke test with approved data.
