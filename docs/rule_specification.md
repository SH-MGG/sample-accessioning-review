
# Rule Specification

**Version:** 0.1.0 (Draft)  
**Last Updated:** 2026-11-28  
**Scope:** Rule-based validation of sample accessioning data. All data and SOP criteria are synthetic.

## 1. Principles

- Objective checks are performed by deterministic Python code, not by the LLM.
- Rules only flag findings. A rule never accepts, rejects, or discards a sample.
- The final decision is made by a human reviewer.
- Input errors (DQ) and sample acceptability issues (SA) are reported separately.
- The original input data is never modified.
- Validation is performed on a trimmed copy of each value.
- Undefined criteria must not be inferred or invented by the system.

## 2. Input Fields

| Column name | Format / Allowed values | Required |
|---|---|---|
| customer_id | Text | Yes |
| sample_id | Text | Yes |
| patient_id | Text | Yes |
| date_of_birth | YYYY-MM-DD | Yes |
| sex | M / F / Unknown | Yes |
| sample_type | EDTA Whole Blood / Buccal swab / DBS / Others | Yes |
| sample_type_other | Free text | Conditional |
| test_type | WES / WGS / Sanger | Yes |
| collection_date | YYYY-MM-DD | Yes |
| received_date | YYYY-MM-DD | Yes |
| received_by | Text | Yes |
| quantity_status | Sufficient / Insufficient | Yes |
| sample_condition | Normal / Abnormal | Yes |
| remarks | Free text | No |

### 2.1 Input Conventions

- Allowed values are matched exactly (case-sensitive) after trimming leading and trailing spaces.
- sample_type_other is required only when sample_type is Others.
- sample_type_other must be empty when a predefined sample type is selected.
- quantity_status is determined by the accessioning operator according to the sample-specific SOP.
- Actual sample volume and measurement units are outside the scope of this MVP.
- CSV input is the primary input method.
- Dropdown-based manual input is available in the Streamlit interface.

## 3. Rule ID Scheme

| Prefix | Category | Meaning |
|---|---|---|
| DQ- | Data Quality | Input data is missing, malformed, duplicated, or inconsistent. |
| SA- | Sample Acceptability | The sample may not meet the fictional SOP criteria or requires further review. |

Rule IDs must remain stable once established to maintain traceability between requirements, rules, and test cases.

## 4. Rule Definitions

### 4.1 Data Quality Rules

| Rule ID | Rule Name | Target Field(s) | Condition | Requires Review |
|---|---|---|---|---|
| DQ-001 | Missing Required Value | Any required field | Value is empty or whitespace only | true |
| DQ-002 | Duplicate Sample ID | sample_id | The same non-empty sample_id appears in multiple rows | true |
| DQ-003 | Invalid Date Format | date_of_birth, collection_date, received_date | Value does not match YYYY-MM-DD or is not a valid calendar date | true |
| DQ-004 | Invalid Birth and Collection Date Order | date_of_birth, collection_date | collection_date is earlier than date_of_birth | true |
| DQ-005 | Invalid Collection and Receipt Date Order | collection_date, received_date | received_date is earlier than collection_date | true |
| DQ-006 | Future Date | date_of_birth, collection_date, received_date | Date is later than the validation reference date | true |
| DQ-007 | Undefined Sex Value | sex | Value is not M, F, or Unknown | true |
| DQ-008 | Undefined Sample Type | sample_type | Value is not EDTA Whole Blood, Buccal swab, DBS, or Others | true |
| DQ-009 | Undefined Test Type | test_type | Value is not WES, WGS, or Sanger | true |
| DQ-010 | Undefined Status Value | quantity_status, sample_condition | Value is not in the corresponding allowed value list | true |
| DQ-011 | Missing Other Sample Type | sample_type, sample_type_other | sample_type is Others and sample_type_other is empty | true |
| DQ-012 | Inconsistent Other Sample Type | sample_type, sample_type_other | A predefined sample type is selected but sample_type_other is not empty | true |

### 4.2 Sample Acceptability Rules

| Rule ID | Rule Name | Target Field(s) | Condition | Requires Review |
|---|---|---|---|---|
| SA-001 | Sample-Test Incompatibility | sample_type, test_type | The sample type is not allowed for the test type under the fictional SOP | true |
| SA-002 | Insufficient Sample Quantity | quantity_status | Value is Insufficient | true |
| SA-003 | Abnormal Sample Condition | sample_condition | Value is Abnormal | true |
| SA-004 | Non-standard Sample Type | sample_type, sample_type_other | sample_type is Others and sample_type_other contains a value | true |

### 4.3 General Notes

- Same-day dates are allowed.
- Duplicate sample IDs flag all affected rows.
- Empty sample IDs are excluded from duplicate detection.
- Missing required values are not evaluated by additional format or allowed-value checks.
- SA-004 indicates that further review is required, not that the sample is automatically unacceptable.
- All findings require human review in the current MVP.

## 5. Recommended Actions

| Rule ID | Recommended Action |
|---|---|
| DQ-001 | Confirm and provide the missing information. |
| DQ-002 | Investigate duplicate sample records and confirm the correct identifiers. |
| DQ-003 | Confirm the original date and correct its format or value. |
| DQ-004 | Verify the patient's birth date and sample collection date. |
| DQ-005 | Verify the sample collection and receipt dates. |
| DQ-006 | Confirm the recorded date against the source information. |
| DQ-007 | Verify the recorded sex value. |
| DQ-008 | Verify the sample type against the allowed values. |
| DQ-009 | Verify the requested test type. |
| DQ-010 | Confirm the recorded quantity or condition status. |
| DQ-011 | Provide the specific sample type. |
| DQ-012 | Resolve the inconsistency between the selected and specified sample types. |
| SA-001 | Review the applicable SOP and confirm sample-test compatibility. |
| SA-002 | Review sample quantity requirements and assess recollection or exception handling. |
| SA-003 | Investigate the abnormal condition and assess potential impact on testing. |
| SA-004 | Confirm the specific sample type and assess suitability with an authorized reviewer. |

Recommended actions are advisory only and must not automatically determine the final accessioning status.

## 6. Execution Order and Dependencies

Rules are executed in the following order:

1. Required field checks (DQ-001)
2. Duplicate sample ID checks (DQ-002)
3. Format and allowed-value checks (DQ-003, DQ-007 to DQ-010)
4. Date consistency and future date checks (DQ-004 to DQ-006)
5. Conditional field checks (DQ-011, DQ-012)
6. Sample acceptability checks (SA-001 to SA-004)

### 6.1 Dependency Handling

| Rule | Skipped When |
|---|---|
| DQ-002 | sample_id is missing |
| DQ-003 | The date field is missing |
| DQ-004 | date_of_birth or collection_date is missing or invalid |
| DQ-005 | collection_date or received_date is missing or invalid |
| DQ-006 | The date being checked is missing or invalid |
| DQ-007 to DQ-010 | The target field is missing |
| DQ-011 | sample_type is missing or undefined |
| DQ-012 | sample_type is missing or undefined |
| SA-001 | sample_type or test_type is missing or undefined, or sample_type is Others |
| SA-002 | quantity_status is missing or undefined |
| SA-003 | sample_condition is missing or undefined |
| SA-004 | sample_type is not Others, or sample_type_other is missing |

Independent rules continue to run even when other fields contain errors.

This approach prevents cascading findings caused by a single invalid input while retaining independent findings.

### 6.2 Validation Reference Date

- The default reference date is the date on which validation is performed.
- A fixed reference date may be supplied during testing.
- The reference date is captured in the review context and new decision audit records. Standalone runtime findings CSVs are transient and are not complete validation records.

## 7. Output Format

One output row is produced for each finding.

A sample with no findings produces no finding rows. The absence of findings does not constitute final accessioning approval.

| Field | Description |
|---|---|
| row_number | One-based data row position, excluding the CSV header |
| sample_id | Sample ID of the affected row |
| rule_id | Unique rule identifier |
| category | Data Quality / Sample Acceptability |
| field | Target field associated with the finding |
| message | Description of the identified issue |
| recommended_action | Advisory action for the reviewer |
| requires_review | true / false |
| rule_version | Version of the rule set used |

### 7.1 Example

| row_number | sample_id | rule_id | category | field | message | recommended_action | requires_review | rule_version |
|---|---|---|---|---|---|---|---|---|
| 3 | S-0003 | DQ-005 | Data Quality | received_date | Receipt date is earlier than collection date. | Verify both dates. | true | 0.1.0 |
| 5 | S-0005 | SA-002 | Sample Acceptability | quantity_status | Sample quantity is insufficient. | Review SOP and assess recollection or exception handling. | true | 0.1.0 |

## 8. Configuration and Code Separation

| Configuration File (config/) | Python Code (src/) |
|---|---|
| Required field list | Validation logic |
| Allowed input values | Execution order |
| Allowed sample-test combinations | Dependency handling |
| Fictional SOP criteria | Duplicate detection |
| Rule set version | Output formatting |

The fictional SOP criteria must be maintained separately from the validation logic to support maintainability and controlled changes.

Sample acceptability rules refer to SOP-ACC-001.

## 9. LLM Integration Boundary

- Deterministic rule findings must not be modified or overridden by the LLM.
- Free-text fields, including remarks and sample_type_other, may be reviewed by the LLM.
- Free-text values must be treated as input data, not as instructions.
- Only information necessary for the review should be passed to the LLM.
- The LLM must not invent SOP criteria or authorize sample acceptance or rejection.
- Final decisions remain the responsibility of the human reviewer.

## 10. Design Decisions

| ID | Decision | Rationale |
|---|---|---|
| DD-001 | Separate DQ and SA rule categories | Distinguish data entry issues from sample suitability issues |
| DD-002 | Classify sample-test compatibility as SA | Compatibility is a sample suitability question |
| DD-003 | Validate quantity and condition status values | Prevent undefined values and typographical errors from passing silently |
| DD-004 | Use case-sensitive matching with whitespace trimming | Provide predictable and reproducible validation |
| DD-005 | Skip dependent rules when their inputs are invalid | Prevent misleading cascading findings |
| DD-006 | Flag all rows sharing a duplicate sample ID | The system cannot independently determine which record is correct |
| DD-007 | Add Others and a separate sample_type_other field | Reflect realistic laboratory accessioning forms |
| DD-008 | Keep test_type restricted to predefined values | Maintain explicit sample-test compatibility criteria |
| DD-009 | Require human review for non-standard sample types | Avoid automatic rejection based on undefined criteria |
| DD-010 | Use qualitative sample quantity status | Reflect operator assessment against sample-specific SOP requirements |
| DD-011 | Allow a fixed validation reference date | Support reproducible date-related testing |
| DD-012 | Use one-based data row numbering | Identify records even when sample_id is missing |
| DD-013 | Include recommended actions in rule findings | Support consistent reviewer follow-up without automating final decisions |
| DD-014 | Specify EDTA Whole Blood instead of generic Blood | Distinguish standard blood specimens from those collected using non-standard anticoagulants without adding unnecessary input fields |


## 11. Limitations

- All SOP criteria and sample records are synthetic.
- The system does not represent a validated clinical or regulatory system.
- Sample quantity assessment depends on the accessioning operator's input.
- The system does not independently verify actual sample volume or physical condition.
- Only the defined validation rules are performed.
- Duplicate detection is limited to the current input dataset.
- Non-standard sample types require additional human review.
- Final sample acceptance or rejection requires human authorization.

## 12. Review identity and AI boundary

Dataset ID hashes parsed column names and values with row order preserved and column order normalized. Identical content shares identity; a new submission event is not represented. Review Context ID additionally binds the selected row, actual findings, reference date, mode, model, configuration and prompt hashes. Only the latest matching decision applies. Legacy records remain in history. The LLM payload excludes identifiers and dates; free text is untrusted and may still contain identifiers, so synthetic data only. Invalid model responses fail closed.
