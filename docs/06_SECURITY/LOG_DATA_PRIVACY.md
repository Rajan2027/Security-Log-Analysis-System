# LOG DATA PRIVACY

**Phase:** 07 | **Status:** DRAFT [PROPOSED]. This is a design document, not legal advice; applicable data-protection rules depend on where and how the system is used.

## 1. Principle
Logs contain personal and sensitive operational data. Use only logs you are authorized to analyze (your own lab systems, synthetic data, or properly permitted public samples), and collect only what the analysis needs.

## 2. Data classification
| Data | Examples | Treatment |
|---|---|---|
| Identifiers | Usernames, IP addresses, hostnames | Personal/operational data: role-restricted, retention-limited |
| Secrets possibly present | Passwords typed as usernames, tokens in URLs/messages, API keys | Detect and mask on display/export; never place in app logs |
| Raw log content | Original lines | High sensitivity; encoded on display; deleted with upload |
| Credentials | Password hashes | Strong hashing, never returned by API |
| Audit records | Actions with usernames/IPs | Retained for accountability; no secrets |

## 3. Controls
| ID | Control |
|---|---|
| SR-PRV-01 | Secret-pattern masking (configurable) in UI views and exports; raw access limited to Admin/Analyst and itself audited |
| SR-PRV-02 | Application logs never include passwords, tokens, session IDs or full raw log bodies |
| SR-PRV-03 | Viewer role and exports see masked values by default |
| SR-PRV-04 | Retention policy (proposed default 90 days, configurable); deletion of an upload removes events, failures, files and links |
| SR-PRV-05 | Backups encrypted, access-restricted, retention-aligned; restore procedure tested |
| SR-PRV-06 | Sample/test data is synthetic or lab-generated; real third-party logs are not committed to the repository |

## 4. Known limitations
Secret detection by pattern is imperfect (false negatives); masking is best-effort and documented as such. Deleted data may persist in older backups until they expire.

## 5. Questions for you
Will real organizational logs ever be used (e.g., from your internship contexts)? If so, written permission and anonymization are needed. For the academic project, I recommend synthetic and self-generated lab logs only.
