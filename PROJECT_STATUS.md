
# Project Status

**Last Updated:** 2026-11-28
**Current Phase:** Phase 2 - SOP and Data Definition
**Current Task:** Task 2-3 - Synthetic Sample Data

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
  - [ ] Task 2-3: Synthetic sample data
  - [ ] Task 2-4: Test case definition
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

Task 2-3: Generate synthetic sample accessioning data.

Required work:
- Create a CSV dataset containing all 14 input fields.
- Include normal samples and predefined error scenarios.
- Include non-standard sample types and free-text remarks.
- Ensure coverage of all 16 deterministic validation rules.
- Use entirely fictional identifiers and patient information.

## 6. Pending Decisions

- Synthetic dataset size and scenario coverage.
- LLM provider and API integration method.
- Review history storage format.

## 7. Known Limitations

- Configuration smoke test passed.
- Validation code has not been implemented.
- Individual validation rules have not been tested.
- All SOP criteria are fictional.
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
