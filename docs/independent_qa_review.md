# Independent AI-assisted QA review

Review date: 2026-11-29. Reviewer: Claude, acting separately from the primary implementation workflow (not a human independent auditor). Input: pre-audit commit `c1004bc`, tag `v0.1.0-pre-audit`. Static review and selected function probes; full pytest, UI, and Live API were not executed by Claude. Earlier Claude setup assistance means independence is role-based, not absolute. Original findings: 0 Critical, 2 High, 7 Medium, 8 Low. Severity retained from reviewer; dispositions are project-owner/ChatGPT remediation decisions, not a second independent certification.

| ID | Severity | Finding | Disposition / evidence |
|---|---|---|---|
| F-01 | High | Invalid model output could become no concern | Patch A: strict schema, fail closed; invalid-response fixtures |
| F-02 | High | Audit ID collision, overwrite, unknown columns, corruption | Patch B: max ID, same-process lock, atomic replace, preservation and negative tests; multi-process and tamper resistance deferred |
| F-03 | Medium | Missing review metadata | Patch B: context/version/evidence fields and offset timestamp; original dataset persistence deferred |
| F-04 | Medium | Stale decision after changed review conditions | Patch B: context fingerprint, latest decision only, context tests |
| F-05 | Medium | Flagged decision without rationale | Patch B: rationale gate/test |
| F-06 | Medium | Excess external fields and Other text trusted | Patch A: allowlist, untrusted text, payload test; no automatic free-text de-identification |
| F-07 | Medium | Live injection resistance not proven | Patch A: negative fixtures; actual Live resistance unverified |
| F-08 | Medium | Documentation/evidence stale | Patch C: reports and evidence; local review pending |
| F-09 | Medium | SDK missing | Patch C: dependency declaration; exact SDK version and fresh installation pending |
| F-10 | Low | Raw exceptions, no timeout, empty response | Patch A: sanitized provider errors, timeout and empty response handling; retries/partial results deferred |
| F-11 | Low | Mock substring false positives and Other omitted | Patch A: targeted tests and Other review; not semantic accuracy validation |
| F-12 | Low | Spreadsheet formula injection | Patch B: neutralize export copy; test |
| F-13 | Low | Unverified row/reviewer | Patch B: explicit reviewer and selected row checks; authentication deferred |
| F-14 | Low | Specification typo/status labels/hardcoded rule count | Patch C: documentation correction and configured count; UI retest pending |
| F-15 | Low | Runtime files and stale example model | Patch C: ignore rules/model configuration; tracked runtime files must be untracked separately |
| F-16 | Low | Boundary and configuration test gaps | Deferred; no new domain rules |
| F-17 | Low | Fixed default date and maintainability | Patch C: date.today(); broader refactoring deferred |

Evidence: [Patch A](evidence/patch_a.txt), [Patch B](evidence/patch_b.txt), [UAT](uat_report.md). No claim of compliance or production readiness.
