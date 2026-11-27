
# Project Status

**Last Updated:** 2026-11-28
**Current Phase:** Phase 3 - Python Rule-based Validation
**Current Task:** Implement Deterministic Validation Engine

## 1. Project Objective

Develop an AI-assisted sample accessioning review system
for a fictional molecular diagnostic laboratory.

The project demonstrates domain-specific workflow improvement,
deterministic validation, LLM-assisted review, human oversight,
data integrity awareness, and traceability.

## 2. Progress

- [x] Phase 1: Development environment and GitHub setup
- [ ] Phase 2: SOP and data definition
  - [x] Task 2-1: Rule specification draft
  - [x] Task 2-2: Fictional SOP configuration
  - [x] Task 2-3: Synthetic sample data
  - [x] Task 2-4: Test case definition
- [ ] Phase 3: Python rule-based validation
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

Phase 3: Implement the deterministic Python validation engine.

Required work:
- Load and validate YAML configuration.
- Load CSV input without modifying the original data.
- Implement all 16 DQ and SA rules.
- Implement rule dependencies and execution order.
- Generate structured validation findings.
- Compare actual findings with predefined expected findings.
- Add automated tests for boundary and exception cases.

## 6. Pending Decisions

- LLM provider and API integration method.
- Review history storage format.

## 7. Known Limitations

- Configuration and CSV loading smoke tests passed.
- Validation code has not yet been implemented.
- Expected rule findings have not yet been verified.
- Additional boundary and exception tests are required.
- LLM evaluation has not yet been performed.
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
