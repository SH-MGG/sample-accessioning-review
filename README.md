# AI-Assisted Sample Accessioning Review System

A synthetic-data proof of concept for molecular diagnostic
sample accessioning, combining deterministic Python checks
with advisory AI review and explicit human decisions.

## Project Portfolio

[📄 View Project Portfolio (PDF, Korean)](docs/AI_Enablement_Portfolio.pdf)

## Project Status

- **Automated Tests:** 71/71 PASS
- **User Acceptance Testing:** 7 PASS / 1 BLOCKED
- **Mock Workflow:** Verified
- **Gemini Live API:** Successful response not yet verified
- **Final Regression:** 71/71 PASS
  (Windows, Python 3.12.3)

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

## Application screenshots

All screenshots show synthetic data and the local Mock simulator, not live Gemini output or evidence of LLM accuracy. The captured reference date is 2026-11-29. Decision counts reflect the local review history at the time of capture.

### 1. Dashboard and sample review

The dashboard summarizes 25 synthetic samples, 20 deterministic findings and 8 mock review flags. Reviewers can inspect structured data and record an explicit final decision.

[![Dashboard and sample review](docs/images/01_dashboard.png)](docs/images/01_dashboard.png)

### 2. Flagged sample and human review

Sample S0024 triggers three sample-acceptability rules. Mock review highlights a non-standard sample type and an exception request. A prior decision is retained in history but requires re-review when its review context changes or is missing. Flagged samples require reviewer rationale.

[![Flagged sample review](docs/images/04_flagged_sample_review.png)](docs/images/04_flagged_sample_review.png)

### 3. Integrated findings

The combined table presents deterministic rule IDs, mock review categories and human decisions. Flagged records are highlighted and the results can be exported as CSV.

[![Integrated findings table](docs/images/02_integrated_findings.png)](docs/images/02_integrated_findings.png)

### 4. Decision audit trail

Historical and newer decisions remain visible, with dataset identifiers where available. Legacy entries without a matching review context are not automatically applied to the current review.

[![Decision audit trail](docs/images/03_audit_trail.png)](docs/images/03_audit_trail.png)

## Quick start (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -v
python -m streamlit run app.py
```

Use the default synthetic dataset and Mock mode; no key required. Set the reference date to **2026-11-28** for the historical baseline (25 records, 20 Python findings, 8 mock flags). Default reference date is the current date. For optional Live mode, copy `.env.example` to `.env`, enter a private Gemini API key, confirm model access, and select Live manually. Never submit actual patient data. Live provider returned 503 in testing; the suggested model name is not a guarantee of availability. No silent mock fallback.

The direct dependencies are listed in requirements.txt; the local Gemini SDK version was verified as 3.6.1 and `pip check` reported no broken requirements. A clean installation remains to be verified. The historical environment snapshot is not a complete lockfile.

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
