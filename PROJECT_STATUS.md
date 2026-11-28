
# Project Status

**Last Updated:** 2026-11-28
**Current Phase:** Phase 4 - LLM-assisted Review
**Current Task:** Implement LLM Review Module

## 1. Project Objective

Develop an AI-assisted sample accessioning review system
for a fictional molecular diagnostic laboratory.

The project demonstrates domain-specific workflow improvement,
deterministic validation, LLM-assisted review, human oversight,
data integrity awareness, and traceability.

## 2. Progress

- [x] Phase 1: Development environment and GitHub setup
- [x] Phase 2: SOP and data definition
  - [x] Task 2-1: Rule specification draft
  - [x] Task 2-2: Fictional SOP configuration
  - [x] Task 2-3: Synthetic sample data
  - [x] Task 2-4: Test case definition
- [x] Phase 3: Python rule-based validation
- [ ] Phase 4: LLM-assisted review
- [ ] Phase 5: Human-in-the-loop and review history
- [ ] Phase 6: Streamlit UI
- [ ] Phase 7: Testing and portfolio documentation

## 3. Source of Truth

- README.md: Project overview
- docs/requirements_freeze.txt: Frozen requirements
- docs/rule_specification.md: Rule definitions and design decisions
- docs/development_log.md: Development history
- PROJECT_STATUS.md: Current progress and handover information
- docs/sop_acc_001.md: Fictional sample accessioning SOP
- config/validation_rules.yaml: Machine-readable validation configuration
- data/synthetic_samples.csv: Synthetic input dataset
- tests/expected_findings.csv: Predefined expected rule findings
- src/validator.py: Deterministic validation engine
- tests/test_validator.py: Automated validation tests
- docs/validation_report.md: Executed validation results

## 4. Confirmed Design Decisions

- CSV is the primary input method.
- The input dataset contains 14 fields.
- DQ rules address input data quality.
- SA rules address sample acceptability.
- There are currently 16 validation rules.
- Sample quantity is recorded as Sufficient or Insufficient.
- Sample types include EDTA Whole Blood, Buccal swab, DBS, and Others.
- Others requires a separate sample_type_other value.
- Test types are restricted to WES, WGS, and Sanger.
- Deterministic findings cannot be overridden by the LLM.
- Final accessioning decisions require human authorization.
- All sample data and SOP criteria are fictional.

## 5. Next Task

Phase 4: Implement LLM-assisted review.

Required work:
- Define the LLM prompt and structured output format.
- Minimize information shared with the LLM.
- Implement mock mode and actual API integration.
- Prevent LLM modification of deterministic findings.
- Handle invalid responses and API failures.
- Evaluate unstructured remarks and prompt injection cases.

## 6. Pending Decisions

- LLM provider and API integration method.
- Review history storage format.

## 7. Known Limitations

- Deterministic validation tests: 21/21 passed.
- All 16 defined rules are covered by test scenarios.
- Complete code coverage has not been established.
- Persistent validation metadata requires further work.
- Comprehensive configuration validation is not implemented.
- LLM review has not yet been implemented or evaluated.
- Human review workflow and UI are not yet implemented.
- All data and SOP criteria are fictional.
- This project is a PoC, not a validated clinical system.

## 8. AI Collaboration and Handover

Both Claude and ChatGPT may assist with development.

When continuing development:
1. Read the existing project files.
2. Review this status document and the development log.
3. Preserve confirmed requirements and design decisions.
4. Explain proposed changes before modifying the design.
5. Provide step-by-step instructions suitable for a beginner.
6. Do not claim that unexecuted tests have passed.
7. Update the development log and project status after each task.
8. Maintain clear Git commit history.

The user retains responsibility for domain-specific decisions,
review, and final approval.


## 9. Future Enhancements / Backlog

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
