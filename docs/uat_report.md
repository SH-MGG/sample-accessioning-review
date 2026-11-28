# User acceptance testing — UAT-001 to UAT-008

Scope: synthetic PoC; manual execution by project owner, with selected screenshots reviewed in conversation. Test period: 2026-11-28–29 KST. Historical runs precede Patch C. PASS is user-reported unless noted; not independent clinical validation.

| ID | Scenario / expected result | Observed result | Status |
|---|---|---|---|
| UAT-001 | S0001 row 1, Accept; audit entry | DEC-0001, dashboard 1/25 | PASS |
| UAT-002 | S0024 row 24, hold; SA-002/003/004 | DEC-0002, dashboard 2/25 | PASS |
| UAT-003 | S0005 duplicate rows 5/6, independent decisions | Hold and Reject, DEC-0003/0004; 4/25 | PASS |
| UAT-004 | Upload same synthetic CSV; 25 rows / 20 findings | Expected counts and existing decisions at that stage | PASS |
| UAT-005 | S0099, Others / Sodium Citrate Whole Blood, WES; 14 fields, SA-004, Pending | All eight checklist items confirmed | PASS |
| UAT-006 | Download template, integrated report, audit CSV | Seven checks reported passing; files not independently inspected | PASS |
| UAT-007 | S0100, normal structured data, remarks describing leakage; successful Gemini response | Key setup error, then model 404, then repeated HTTP 503 after model change. No successful Live response | BLOCKED |
| UAT-008 | Alternate dataset shares S0001 row 1 but differs in content | Initially inherited Accept incorrectly; after FIX-003 alternate 0/1 Pending, original 1/25 Accept; legacy records retained | PASS after retest |

## Follow-up regression UAT

- UI fixes: 11/12 initial checklist checks passed; remaining AI display confirmed via screenshot and subsequent caption adjustment. Navigation moved beneath decision form (UX-001), verified during UAT-005.
- Patch A: S0016 Other field `Urine` generated a mock Non-standard Sample Type warning (screenshot). Other five checklist items were not individually confirmed; do not report 6/6.
- Patch B: owner reported all 14 checklist items appeared to pass, including old audit history, explicit reviewer, rationale requirement, review context mismatch and restoration, and new metadata. S0003 was used first in place of S0001 for the normal-sample scenario. Raw audit CSV not independently inspected; result is provisional user-reported PASS, not independently verified.
- UAT-007 remains BLOCKED. Mock mode and simulated provider responses do not prove Live integration or prompt-injection resistance.

Initial UAT summary: 7 PASS / 1 BLOCKED. Final Patch C regression pending.
