# Issue and remediation log

Historical issue lifecycle: discovered in UAT, investigated, corrected, regression-tested and manually retested where noted. Closure is within PoC scope, not regulatory validation.

| ID | Observation | Correction / verification | Status |
|---|---|---|---|
| FIX-001 | Hold / Query Submitter label | On Hold, legacy history retained | Closed |
| FIX-002 | Mock results ambiguous | Explicit mock banners/labels | Closed |
| FIX-003 | Alternate CSV inherited decision for same row/sample ID | SHA-256 dataset identity; stale results invalidated; 34 tests passed; UAT-008 retest | Closed |
| FIX-004 | Other field always editable | Conditional manual entry | Closed |
| FIX-005 | No input looked like positive approval | Neutral no-input state; blue no additional concern; warning for concerns; caption change | Closed |
| FIX-006 | Selection reset after save | Stable row selection and no default Accept | Closed |
| FIX-007 | Navigation friction | Previous, Next, Next Pending | Closed |
| UX-001 | Navigation above review content | Move below final decision; UAT-005 | Closed |
| EXT-001 | API configuration/model availability | Key configured privately; provider recommended new model after 404; repeated 503 | Blocked |

FIX-003 reproduction: baseline S0001 row 1 accepted, then load `data/synthetic_samples_alt.csv`, which has a different patient and specimen but same row/sample ID. Original code joined decisions using only row/sample ID. Corrected code includes dataset identity; subsequent Patch B also binds review context. Legacy entries remain historical. Evidence: [34-case log](evidence/fix003.txt), [UAT](uat_report.md), commit `8deac90`.

Independent review F-01–F-17 dispositions: [review matrix](independent_qa_review.md).
