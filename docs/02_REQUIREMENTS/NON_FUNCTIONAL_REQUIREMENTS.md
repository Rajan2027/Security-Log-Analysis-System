# NON-FUNCTIONAL REQUIREMENTS

**Phase:** 03 | **Status:** DRAFT [PROPOSED]. Numeric targets are proposals to be measured in Phase 10/11; none are verified.

## Security (NFR-SEC)
| ID | Requirement |
|---|---|
| NFR-SEC-01 | Mitigate OWASP-style risks: SQL injection (parameterized queries), XSS (output encoding), CSRF, broken access control, session attacks, path traversal |
| NFR-SEC-02 | Uploaded files treated as untrusted: type/size/content validation, generated storage names, no execution, no path from user input |
| NFR-SEC-03 | Server-side authorization on every endpoint (least privilege) |
| NFR-SEC-04 | Rate limiting on login and upload endpoints |
| NFR-SEC-05 | Secrets only in environment/secret store, never in code, logs or exports |
| NFR-SEC-06 | Passwords, tokens and session IDs never appear in logs, dashboards or reports; secret-looking values in ingested logs are maskable |
| NFR-SEC-07 | Security headers and secure cookie flags |
| NFR-SEC-08 | Dependency vulnerability scan before release |
| NFR-SEC-09 | Parsers must not be vulnerable to catastrophic regex backtracking (input length limits, tested) |

## Performance (NFR-PERF) — proposed targets
| ID | Target |
|---|---|
| NFR-PERF-01 | Ingest a 10 MB auth.log within a time to be measured; UI stays usable (async processing with progress if > a few seconds) |
| NFR-PERF-02 | Event search page returns in ≤ 2 s for ~100k stored events on the dev machine |
| NFR-PERF-03 | Dashboard loads in ≤ 3 s at the same volume |
Targets will be revised after baseline measurement.

## Reliability and Data Integrity
| ID | Requirement |
|---|---|
| NFR-REL-01 | Ingestion is atomic per file or clearly reports partial results; no data corruption on failure |
| NFR-REL-02 | Detection is deterministic and repeatable |
| NFR-REL-03 | Backup and restore procedure documented |

## Usability and Accessibility
| ID | Requirement |
|---|---|
| NFR-UX-01 | Responsive: mobile, tablet, laptop, desktop; no horizontal page overflow |
| NFR-UX-02 | Target WCAG 2.1 AA: keyboard navigation, contrast, focus states, labels |
| NFR-UX-03 | Loading, empty, success and error states for every data view |
| NFR-UX-04 | Reduced-motion support; no decorative animation |
| NFR-UX-05 | Severity is never conveyed by colour alone |

## Maintainability and Portability
| ID | Requirement |
|---|---|
| NFR-MNT-01 | Modular parsers and rules so new formats can be added without rewriting the core |
| NFR-MNT-02 | Reproducible setup with documented run commands (Docker optional) |
| NFR-MNT-03 | Automated tests for parsers and every rule |
| NFR-MNT-04 | Documentation kept current with the code |

## Privacy
| ID | Requirement |
|---|---|
| NFR-PRV-01 | Only authorized/lab logs used; usernames and IPs treated as personal data |
| NFR-PRV-02 | Deletion and retention controls (P1/P2) |

## Integrity of Claims
| ID | Requirement |
|---|---|
| NFR-CLM-01 | No fabricated metrics; features labelled with true status (NOT STARTED … VERIFIED) |
