
# Deterministic Validation Report

**Report ID:** VR-001
**Rule Set Version:** 0.1.0
**Test Date:** 2026-11-28
**Validation Reference Date:** 2026-11-28
**Status:** Passed within the defined test scope

## 1. Objective

To verify that the deterministic validation engine
operates according to the predefined rule specification
and fictional SOP criteria.

## 2. Reference Documents

- docs/rule_specification.md
- docs/sop_acc_001.md
- config/validation_rules.yaml
- tests/expected_findings.csv

## 3. Test Environment

| Item | Value |
|---|---|
| Operating System | Windows |
| Python | 3.12.3 |
| pytest | 9.2.0 |
| Test Dataset | Synthetic sample accessioning data |
| Sample Records | 25 |
| Input Fields | 14 |
| Defined Rules | 16 |

## 4. Functional Validation Results

| Test Item | Expected | Actual | Status |
|---|---|---|---|
| Total sample records | 25 | 25 | PASS |
| Total findings | 20 | 20 | PASS |
| Records with findings | 18 | 18 | PASS |
| Records without findings | 7 | 7 | PASS |
| Data Quality findings | 13 | 13 | PASS |
| Sample Acceptability findings | 7 | 7 | PASS |
| Rule coverage | 16/16 | 16/16 | PASS |
| Row-level expected findings | All matched | All matched | PASS |

## 5. Automated Test Results

| Test Category | Verification | Status |
|---|---|---|
| Functional testing | Expected and actual rule findings | PASS |
| Rule coverage | All 16 rules triggered | PASS |
| Duplicate detection | All affected records flagged | PASS |
| Normal sample handling | No unexpected findings | PASS |
| Multiple findings | Independent findings retained | PASS |
| Data preservation | Original input unchanged | PASS |
| Human oversight | Findings require human review | PASS |
| Traceability | Rule version recorded | PASS |
| Boundary testing | Calendar dates and same-day dates | PASS |
| Dependency handling | Invalid or missing dependent values | PASS |
| Input normalization | Whitespace and case sensitivity | PASS |
| Exception handling | Missing CSV column | PASS |

### Test Summary

- Total automated test cases: 21
- Passed: 21
- Failed: 0
- Pass rate: 100%
- Initial execution time: 1.32 seconds

## 6. Supporting Evidence

- tests/test_validator.py
- tests/expected_findings.csv
- Historical runtime findings CSV (available in pre-audit Git history)
- [Archived Phase 3 test log](evidence/phase3.txt)

## 7. Limitations

- All test data and SOP criteria are synthetic.
- Rule coverage does not represent complete code coverage.
- Test results apply only to the defined test scenarios.
- Persistent validation metadata and comprehensive
  configuration schema validation remain future improvements.
- At Phase 3, LLM performance had not yet been evaluated.
- At Phase 3, human review had not yet been implemented.
- This report does not establish clinical validation
  or regulatory compliance.

## 8. Conclusion

The deterministic validation engine met all predefined
acceptance criteria within the executed test scope.

All 21 automated test cases passed, and all 16 defined
validation rules were represented in the test results.

The engine is suitable for progression to the next
proof-of-concept development phase: LLM-assisted review.

## 9. Subsequent system regression evidence (2026-11-28–29 KST)

| Stage | Cases passed | Duration | Evidence |
|---|---:|---:|---|
| FIX-003 | 34/34 | 1.86 s | [log](evidence/fix003.txt) |
| UI fixes | 37/37 | 2.31 s | [log](evidence/ui_fixes.txt) |
| Patch A | 57/57 | 2.49 s | [log](evidence/patch_a.txt) |
| Patch B | 71/71 | 2.59 s | [log](evidence/patch_b.txt) |

Latest confirmed user run: commit `6612948`, 21 deterministic, 26 LLM and 24 review-manager cases (parameterized cases included). Baseline dataset: 25 rows, 20 deterministic findings (13 DQ, 7 SA), 8 mock flags after Patch A (previously 7). Mock counts are not clinical performance metrics. Negative response fixtures and same-process threaded audit writes are tested; real Live API, multi-process concurrency and UI automation are not established. See [UAT](uat_report.md) and [independent review](independent_qa_review.md). Patch C requires a fresh local regression and dependency verification.
