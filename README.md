# AI-Assisted Sample Accessioning Review System

A synthetic-data proof of concept for molecular diagnostic sample accessioning, combining deterministic Python checks with advisory AI review and explicit human decisions.

**Status:** Mock workflow demonstrated; 71/71 automated cases passed at Patch B (`6612948`). Initial manual UAT: 7 PASS, 1 BLOCKED. Successful Gemini Live response has not been verified. Patch C final local regression pending.

## Why this project

Structured data checks alone may miss information embedded in remarks. This prototype separates objective fictional SOP rules from advisory unstructured-text review, keeping final accessioning decisions with a human reviewer. It demonstrates domain workflow design, risk-based validation and AI-assisted development, not clinical performance.

## Architecture

```mermaid
flowchart TD
    A[CSV or manual synthetic input] --> B[Python: 16 deterministic rules]
    A --> C[Mock simulator or optional Gemini]
    B --> C
    B --> D[Integrated review]
    C --> D
    D --> E[Human decision and rationale]
    E --> F[Local decision audit CSV]
    A --> G[Dataset ID]
    G --> H[Review context fingerprint]
    D --> H
    H --> E
```

- 12 data-quality rules and 4 sample-acceptability rules, based on a fictional SOP.
- AI payload allowlist, untrusted free-text separation, strict response validation, no automatic final approval.
- Dataset and review-context fingerprints prevent inappropriate reuse of prior decisions; old records retained.
- Local atomic audit writes, reviewer input and rationale for flagged samples, formula-neutralized downloads.

## Quick start (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -v
python -m streamlit run app.py
```

Use the default synthetic dataset and Mock mode; no key required. Set the reference date to **2026-11-28** for the historical baseline (25 records, 20 Python findings, 8 mock flags). Default reference date is the current date. For optional Live mode, copy `.env.example` to `.env`, enter a private Gemini API key, confirm model access, and select Live manually. Never submit actual patient data. Live provider returned 503 in testing; the suggested model name is not a guarantee of availability. No silent mock fallback.

The direct dependencies are listed in requirements.txt; exact Gemini SDK version and a clean installation remain to be verified. The historical environment snapshot is not a complete lockfile.

## Verification and development evidence

| Milestone | Passed cases |
|---|---:|
| Deterministic engine | 21 |
| Hybrid MVP | 29 |
| Dataset isolation | 34 |
| UI fixes | 37 |
| AI safety patch | 57 |
| Audit integrity patch | 71 |

See [validation report](docs/validation_report.md), [execution logs](docs/evidence/README.md), [UAT report](docs/uat_report.md), [issue log](docs/issue_log.md), [independent review](docs/independent_qa_review.md), [development log](docs/development_log.md), [rule specification](docs/rule_specification.md) and [fictional SOP](docs/sop_acc_001.md).

## Human-led AI collaboration

The project owner defined domain requirements, ran tests, reported defects and approved scope. Gemini assisted primary implementation; ChatGPT assisted planning, QA and remediation; Claude assisted early setup and later performed a separate static review with function probes. The 17 findings were triaged by risk. The review is AI-assisted, not an independent human audit.

## Limitations

Synthetic data only. Not a clinical LIMS, validated medical system or GMP/GxP compliance demonstration. Mock flags are not LLM accuracy evidence. Reviewer names are self-entered, audit CSV is local and not tamper-proof, and original submissions are not persistently stored. Multi-process writes, authenticated roles, live model robustness, complete coverage and automatic free-text de-identification remain unverified or deferred. See [backlog](PROJECT_STATUS.md).
