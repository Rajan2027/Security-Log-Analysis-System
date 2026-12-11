# TARGET USERS

**Phase:** 04 | **Status:** DRAFT [PROPOSED]. Based on the master prompt and Phase 02 positioning; not validated with real users.

| User type | Maps to role | Goals | Pain points today | Technical level |
|---|---|---|---|---|
| SOC Analyst | Analyst | Triage alerts quickly, understand evidence, document findings | Logs scattered across files; hard to see sequence of events | High |
| Security Administrator | Admin | Control who can do what, tune rules, keep data safe | Opaque rule behaviour; no audit trail | High |
| Security Student / Researcher | Analyst | Learn log analysis safely, see why a rule fired, experiment | Heavy tools (Wazuh, Elastic) are hard to set up and explain | Low to medium |
| Reviewer / Instructor (added, to confirm) | Viewer | Inspect results without changing anything | Cannot verify claims in a report | Medium |

## Primary user (design priority)
Security student/analyst-in-training who uploads logs and needs *explanations*. Secondary: analyst who needs speed.

## Notes
- The Viewer role is a proposal; confirm in Phase 03 approval.
- Real-user validation (2-3 people) is recommended before Phase 06.
