
# SOP-ACC-001: Sample Accessioning and Acceptability

| Document Information | Details |
|---|---|
| Document ID | SOP-ACC-001 |
| Version | 0.1.0 |
| Status | Draft |
| Last Updated | 2026-11-28 |
| Application | Fictional Molecular Diagnostic Laboratory |

## 1. Purpose

To define standardized criteria for sample accessioning,
sample acceptability review, and exception handling.

This SOP is fictional and intended solely for the
development and testing of a proof-of-concept system.

## 2. Scope

This SOP applies to samples submitted for the following tests:

- Whole Exome Sequencing (WES)
- Whole Genome Sequencing (WGS)
- Sanger Sequencing

The procedure covers initial sample receipt, data review,
sample acceptability assessment, and final accessioning decisions.

## 3. Responsibilities

### 3.1 Accessioning Operator

- Record sample receipt information.
- Verify required information against available source records.
- Assess sample quantity and physical condition.
- Document abnormalities and relevant observations.

### 3.2 Review System

- Identify input data quality issues.
- Flag potential sample acceptability issues.
- Provide advisory findings and recommended actions.
- Preserve the original input data.
- Maintain traceability of review results.

### 3.3 Human Reviewer

- Review identified findings and supporting information.
- Investigate discrepancies and potential quality issues.
- Determine whether exception handling is appropriate.
- Make and document the final accessioning decision.

## 4. Sample Acceptability Criteria

### 4.1 Sample Type and Test Compatibility

The following sample types are defined as standard samples:

- EDTA Whole Blood
- Buccal swab
- DBS (Dried Blood Spot)

| Sample Type | WES | WGS | Sanger |
|---|---|---|---|
| EDTA Whole Blood | Allowed | Allowed | Allowed |
| Buccal swab | Allowed | Allowed | Allowed |
| DBS | Allowed | Not allowed | Allowed |
| Others | Review required | Review required | Review required |

A standard sample type that is not allowed for the requested
test must be flagged for human review.

Associated rule: SA-001

### 4.2 Sample Quantity

The accessioning operator assesses sample quantity
against the applicable sample-specific requirements.

The assessment is recorded using one of the following values:

- Sufficient
- Insufficient

Samples recorded as Insufficient must be flagged
for human review.

Recollection or exception handling may be considered
by an authorized reviewer.

Actual sample volume thresholds and measurement methods
are outside the scope of this proof of concept.

Associated rule: SA-002

### 4.3 Sample Condition

The accessioning operator assesses the physical
condition of the received sample.

The assessment is recorded as:

- Normal
- Abnormal

Examples of potentially abnormal conditions include:

- Clotting in whole blood
- Sample leakage
- Damaged collection container
- Suspected contamination
- Deteriorated sample condition

Relevant observations should be documented
in the remarks field.

Samples recorded as Abnormal must be flagged
for human review.

Associated rule: SA-003

### 4.4 Non-standard Sample Types

Samples that do not match the defined standard
sample types must be recorded as Others.

The specific sample type must be documented
in the sample_type_other field.

Examples include:

- Sodium Citrate Whole Blood
- Heparin Whole Blood
- Saliva
- Urine
- Tissue

Non-standard samples require additional assessment
of test compatibility and applicable validation evidence.

A non-standard sample must not be automatically rejected
solely because it is not listed as a standard sample type.

Associated rule: SA-004

## 5. Exception Handling

Potential exception cases include:

- Insufficient sample quantity
- Abnormal sample condition
- Non-standard sample type
- Difficulty obtaining a replacement sample
- Special requests from the submitting institution

A request from the submitting institution alone
does not establish sample acceptability.

Exception handling requires human review,
appropriate justification, and documented authorization.

The system may recommend further investigation
but must not authorize exceptions independently.

## 6. Final Accessioning Decision

The following review statuses are used:

| Status | Definition |
|---|---|
| Pending Review | Final review has not been completed |
| Accept | Sample accessioning has been approved |
| On Hold | Additional information or assessment is required |
| Reject | Sample accessioning has been declined |

Only an authorized human reviewer may determine
the final accessioning status.

The absence of automated findings does not
constitute automatic acceptance.

## 7. Documentation and Traceability

The following information should be retained:

- Original accessioning data
- Identified rule-based findings
- Applicable rule and SOP versions
- AI-assisted review results, when available
- Final human decision
- Decision rationale
- Reviewer identification
- Review date and time

### 7.1 PoC implementation boundary

New human decisions require an explicit reviewer identifier and a rationale when findings require attention. The audit CSV records dataset and review-context IDs, reference date, rule/SOP/model/prompt metadata, finding evidence and an offset-aware timestamp. Legacy records, including `Hold / Query Submitter`, are retained; that label is displayed as `On Hold` when applicable. Decisions from a different context are not applied automatically. The original input and full historical runs are not persisted by this PoC; hashes cannot reconstruct them. Reviewer identity is self-entered, not authenticated. CSV storage is not a tamper-proof audit system.

## 8. Limitations

- This SOP is entirely fictional.
- The compatibility matrix is defined for demonstration purposes.
- The criteria must not be applied to actual clinical samples.
- Physical sample assessment depends on operator input.
- This document does not establish actual laboratory
  validation or regulatory compliance.

## 9. Revision History

| Version | Date | Description |
|---|---|---|
| 0.1.0 | 2026-11-28 | Initial fictional SOP draft |
