# Development Log

## 2026-11-28 | Phase 1-1: Development environment

* Checked Python and Git (Git was not installed; installed it first).
* Created project folder and virtual environment (python -m venv .venv).
* Initialized Git repository.
* AI assistance (Claude): requirements review and setup guidance. I ran every command myself and checked the results.

## 2026-11-28 | Phase 1-2: Project structure

* Created folder structure, .gitignore, .env.example, requirements.txt, README draft.
* AI assistance (Claude): provided the file contents. I reviewed .gitignore to confirm .venv and .env are excluded.
* 

## 2026-11-28 | Phase 1-3: GitHub repository

* Created GitHub repository and pushed the initial commit (branch: main).

* Verified that .venv and .env are not tracked.

* AI assistance (Claude): guided repository creation and remote setup. I ran the commands and verified the result on GitHub.

## 2026-11-28 | Phase 2-1: Rule Specification

- Created `docs/rule_specification.md` (v0.1.0 draft).
- Defined 16 deterministic validation rules:
  - 12 Data Quality rules (DQ-001 to DQ-012).
  - 4 Sample Acceptability rules (SA-001 to SA-004).
- Added `Others` to the allowed sample types and introduced
  `sample_type_other` as a conditional input field.
- Retained predefined test types without an Others option.
- Defined rule execution order, dependency handling,
  recommended actions, and output structure.
- Established a reproducible validation reference date
  and one-based data row numbering.
- Maintained human oversight for final accessioning decisions.

### AI Assistance and Human Review

- Claude: Initial rule specification draft and design proposals.
- ChatGPT: Design review, specification refinement,
  and continuation of project development.
- User: Defined domain-specific requirements, reviewed design
  decisions, and confirmed the saved document and Markdown preview.

### Status

- Rule specification drafted and saved.
- Python implementation and validation testing not yet performed.
- Next task: Define fictional SOP criteria and configuration.

