# pysec-triage

A Python CLI that runs deterministic static analysis with Bandit, filters findings by severity, and uses the Gemini API to separate real security issues from likely false positives with suggested fixes.

## Architecture

```mermaid
flowchart LR
    A[Python Target] --> B[Bandit SAST]
    B --> C[Severity Filter]
    C -->|--scan-only| D[CLI Output]
    C -->|default| E[Gemini API Review]
    E --> F[CLI / JSON / Markdown Report]
```

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
# Add your GEMINI_API_KEY to .env
```

## Usage

```bash
python -m app.cli samples/sample_code.py --scan-only
python -m app.cli samples/sample_code.py --min-severity MEDIUM --markdown report.md
python -m app.cli samples/sample_code.py --model gemini-3.5-flash-lite --out output.json
```

## Tests

```bash
python -m pytest -v
python -m bandit -r app/ -ll
```

## Evaluation & Limitations

Tested on `samples/sample_code.py` (8 total Bandit findings) using `gemini-3.5-flash-lite`:

| Rule | Target / Function | Bandit Severity | Expected | Model Verdict | Priority |
| :--- | :--- | :--- | :--- | :--- | :--- |
| B403 | `import pickle` | LOW | Informational | False | low |
| B404 | `import subprocess` | LOW | Informational | False | low |
| B608 | `build_user_query` | MEDIUM | True positive | True | high |
| B324 | `cache_key_for` | HIGH | False positive | False | low |
| B307 | `run_math` | MEDIUM | True positive | True | high |
| B301 | `load_session_blob` | MEDIUM | True positive | True | high |
| B602 | `run_shell_command` | HIGH | True positive | True | high |
| B311 | `generate_reset_code` | LOW | True positive | True | high |

Notably, the model corrected Bandit's context-blind severity ratings on both `B324` (downgrading a non-security MD5 cache key from `HIGH` to `low` / false positive) and `B311` (escalating `random.randint` used for a reset code from `LOW` to `high` / true positive).

**Observed limitations:**
* **Snippet-only context:** Each finding is sent individually without cross-file call graphs or taint tracking, so callers validating inputs elsewhere cannot be verified.
* **Synthetic benchmark hints:** `samples/sample_code.py` includes descriptive function names and inline comments documenting each pattern, which can make classification easier than on unlabeled production code.
* **External API availability:** Early live runs against `gemini-helium` returned temporary `503 UNAVAILABLE` responses during high-demand periods, and an expired/invalid key triggers `401` errors; this led to adding `APIError` handling in `app/reviewer.py` and using the `--model` flag to fall back to `gemini-3.5-flash-lite`.

## AI Assistance

I selected the project scope, configured the local environment and CI pipeline, ran the live evaluations against Bandit and Gemini, and verified all outputs and tests. I used an AI assistant for code drafting, debugging setup/API errors, and structuring documentation; I reviewed and tested all code before committing.