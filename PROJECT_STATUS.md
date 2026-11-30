# Project Status

**Updated:** 2026-11-30 KST

**Phase:** 9 — configuration, documentation and final local regression completed.

## Current baseline

- Core Mock-mode PoC implemented: 14 fields, 16 rules, 25 synthetic records, 20 deterministic findings and 8 mock flags.
- Patch B commit `6612948`: 71/71 automated tests passed.
- Patch C final local regression: 71/71 automated tests passed (Windows, Python 3.12.3).
- Gemini SDK version 3.6.1 verified; `pip check` reported no broken requirements.
- Initial manual UAT: 7 PASS / 1 BLOCKED.
- Patch B manual checklist reported passing; Patch A S0016 screenshot confirmed, remaining checklist not individually confirmed.
- Mock workflow demonstrated and documented with application screenshots.
- Gemini Live response remains unverified due to repeated HTTP 503 errors. Live UAT remains BLOCKED.
- Project portfolio, source code, development records and validation evidence are published on GitHub.
- Clean-environment installation and comprehensive UI verification remain unverified.

## Source of truth and handover

Read README, AI_GUIDELINES, rule specification, fictional SOP, development log, validation report, UAT report, issue log and independent review matrix.

Git history is the source of truth. Preserve local audit logs; do not commit API keys or runtime exports. Only synthetic data permitted.

This project is a personal proof of concept, not a validated clinical system or a demonstration of GMP/GxP compliance.

## Next steps

- Retest Gemini Live integration when provider availability permits.
- Keep Live UAT labeled BLOCKED until a successful response is verified.
- Verify installation in a clean environment.
- Consider future enhancements listed in the backlog below.

The current Mock-mode portfolio baseline is complete.

## Future Enhancements / Backlog

### FE-001: Customer-level Quality Trend Analysis

**Priority:** Post-MVP  
**Status:** Proposed / Not implemented  
**Proposed Date:** 2026-11-28  
**Proposed by:** User

#### Objective

Extend the current sample-level review system to identify
recurring data quality and sample acceptability issues
across submissions from the same customer.

#### Example Use Cases

- Repeated collection and receipt date inconsistencies
  within submissions from a specific customer.
- Frequent missing or undefined input values.
- Recurring insufficient sample quantity.
- Repeated abnormal sample conditions.
- Frequent submission of non-standard sample types.
- Customer-specific quality improvement recommendations.

#### Python Responsibilities

- Group sample records by customer_id.
- Calculate total sample counts by customer.
- Calculate unique affected record counts.
- Calculate finding counts by Rule ID.
- Calculate affected record rates.
- Identify recurring findings using predefined criteria.
- Generate structured customer-level summaries.

#### LLM Responsibilities

- Interpret aggregated validation results.
- Summarize recurring quality concerns.
- Recommend appropriate follow-up actions.
- Draft internal review notifications.
- Suggest customer-specific process improvement opportunities.

#### Example Notification

Multiple submissions from customer C001 contain collection
and receipt date inconsistencies (DQ-005).

Please review the affected records and verify the customer's
date entry and submission procedures.

#### Data Privacy and Human Oversight

- Use synthetic or appropriately pseudonymized customer IDs.
- Do not transmit patient identifiers or dates of birth.
- Do not transmit raw remarks by default.
- Perform numerical aggregation in Python, not in the LLM.
- Do not infer unsupported root causes.
- All recommendations require human review.
- Customer notifications must not be sent automatically.

#### Proposed Files

- src/customer_analysis.py
- prompts/customer_review_prompt.txt
- tests/test_customer_analysis.py
- data/synthetic_customer_samples.csv

#### Validation Considerations

- Verify aggregation accuracy.
- Prevent double-counting of records with multiple findings.
- Verify customer-level denominators and error rates.
- Test missing customer IDs.
- Verify that LLM summaries preserve calculated statistics.
- Use a separate synthetic dataset for trend demonstrations.

The existing 25-record dataset intentionally contains errors
for rule validation and must not be interpreted as representative
customer quality performance.

#### Implementation Decision

Deferred until completion of the core MVP.

Preserve the existing deterministic validation engine
and sample-level LLM review without unnecessary modification.

### FE-002: User Authentication and Role-Based Access Control

**Priority:** Post-MVP
**Status:** Proposed / Not implemented

- User account management and authentication.
- Role-based access control (RBAC).
- Separate operator, reviewer, and administrator roles.
- Automatic reviewer identification from authenticated accounts.
- Authorization checks for final accessioning decisions.
- Controlled audit trail access and modification.

The current MVP uses manually entered reviewer identifiers
without authentication or authorization verification.

### FE-003: Persistent Sample Accessioning Database

Post-MVP: persist submissions, source data, review runs and historical evidence; support search, cross-submission duplicate handling and transactional multi-process storage. Current CSV audit is not tamper-proof.

### FE-004: API Error Handling and Retry

Post-MVP: bounded exponential backoff, retain deterministic findings when AI fails, clearly mark unavailable review, never silently fall back to mock.

Additional deferred work: broader boundary tests, configuration schema checks, UI automation, free-text de-identification, authenticated access and refactoring.
