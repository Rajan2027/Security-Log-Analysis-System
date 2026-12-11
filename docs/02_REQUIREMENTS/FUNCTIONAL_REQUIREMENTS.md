# FUNCTIONAL REQUIREMENTS

**Phase:** 03 | **Status:** DRAFT [PROPOSED] | Priority: P0 essential, P1 important, P2 advanced, P3 future

## 1. Authentication and Users (FR-AUTH)
| ID | Requirement | Pri |
|---|---|---|
| FR-AUTH-01 | Users sign in with username/email and password; passwords stored only as salted slow hashes | P0 |
| FR-AUTH-02 | Role-based access (Admin, Analyst, Viewer) enforced on the server for every endpoint | P0 |
| FR-AUTH-03 | Failed-login throttling / lockout and generic error messages | P0 |
| FR-AUTH-04 | Session expiry and logout invalidates the session | P0 |
| FR-AUTH-05 | Admin can create, disable users and change roles | P1 |

## 2. Log Ingestion (FR-ING)
| ID | Requirement | Pri |
|---|---|---|
| FR-ING-01 | Upload `.log`/`.txt` files; reject other types by content and extension checks | P0 |
| FR-ING-02 | Enforce configurable max file size (proposed default 10 MB); reject empty files | P0 |
| FR-ING-03 | Upload form captures log type, source name, timezone and assumed year (for auth.log) | P0 |
| FR-ING-04 | Files are never executed or served back as executable content; stored under generated names | P0 |
| FR-ING-05 | Show per-upload result: lines read, parsed, failed, duplicates skipped | P0 |
| FR-ING-06 | Keep original raw lines linked to each event | P0 |
| FR-ING-07 | Second format (web-server access log) | P1 |
| FR-ING-08 | JSON-lines/CSV with field mapping | P1 |
| FR-ING-09 | API ingestion, syslog, Windows exports | P2 |

## 3. Parsing and Normalization (FR-PAR)
| ID | Requirement | Pri |
|---|---|---|
| FR-PAR-01 | Parse auth.log lines into the normalized event schema (timestamp, host, process, user, source IP, port, message, event type) | P0 |
| FR-PAR-02 | Recognize at minimum: failed password, invalid user, accepted password/publickey, session opened/closed, sudo usage | P0 |
| FR-PAR-03 | Convert timestamps to UTC using supplied timezone/year; flag ambiguous year rollover | P0 |
| FR-PAR-04 | Malformed/unrecognized lines are recorded as parse failures, never silently dropped, and never crash ingestion | P0 |
| FR-PAR-05 | Deduplicate events by deterministic hash within a source | P0 |
| FR-PAR-06 | Neutralize log injection: control characters stripped/escaped; all output HTML-encoded | P0 |
| FR-PAR-07 | Mask configurable sensitive fields in views and exports | P1 |

## 4. Detection Rules (FR-DET)
Default thresholds are **proposed starting points to be tuned and tested**, not validated values.
| ID | Rule | Logic (default) | Alert severity | Pri |
|---|---|---|---|---|
| FR-DET-01 | R1 Repeated failed logins | ≥5 failed logins from one source IP within 5 min | Medium | P0 |
| FR-DET-02 | R2 Multi-user failures from one IP | ≥5 distinct usernames failing from one IP within 10 min | High | P0 |
| FR-DET-03 | R3 Success after repeated failures | Successful login from an IP/user within 10 min after ≥5 failures from the same IP | High | P0 |
| FR-DET-04 | R4 Privileged activity anomalies (e.g., repeated sudo failures) | Threshold TBD | Medium | P1 |
| FR-DET-05 | Each rule has a documented description, logic, severity basis, known false positives and false negatives | | P0 |
| FR-DET-06 | Every alert stores rule id/version, parameters used, time window and IDs of triggering events | | P0 |
| FR-DET-07 | Re-running detection on the same data does not create duplicate alerts | | P0 |
| FR-DET-08 | Admin can enable/disable rules and edit thresholds, with audit record | | P1 |
| FR-DET-09 | Unusual-hour and new-source-IP rules (need a baseline definition) | | P2 |

Wording rule: alerts are labelled "suspicious indicator"; nothing is called an attack automatically.

## 5. Alert Management (FR-ALR)
| ID | Requirement | Pri |
|---|---|---|
| FR-ALR-01 | Alert queue with severity, rule, time, source IP/user, status | P0 |
| FR-ALR-02 | Alert detail shows explanation, parameters and the triggering raw lines | P0 |
| FR-ALR-03 | Status workflow: New → Acknowledged → In Progress → Resolved (or False Positive) | P0 |
| FR-ALR-04 | Assign alert to a user (Analyst/Admin) | P1 |
| FR-ALR-05 | Filter, search and sort alerts; pagination | P0 |
| FR-ALR-06 | Alert history of status/assignment changes | P0 |
| FR-ALR-07 | Resolution requires a short note | P1 |

## 6. Search and Filtering (FR-SRCH)
| ID | Requirement | Pri |
|---|---|---|
| FR-SRCH-01 | Filter events by time range, severity, source IP, username, hostname, event type, log source | P0 |
| FR-SRCH-02 | Keyword search over message text | P0 |
| FR-SRCH-03 | Combined filters, sorting, server-side pagination | P0 |
| FR-SRCH-04 | Event detail view with normalized and raw side by side | P0 |

## 7. Dashboard (FR-DASH)
| ID | Requirement | Pri |
|---|---|---|
| FR-DASH-01 | Total events, events by severity, open alerts by severity, recent alerts, top source IPs, top triggered rules, ingestion history | P0 |
| FR-DASH-02 | All figures computed from stored data; empty states when there is no data | P0 |
| FR-DASH-03 | Time-range selector for dashboard metrics | P1 |
| FR-DASH-04 | System health indicators that are actually measured (e.g., DB reachable, last ingestion) | P1 |

## 8. Investigation and Incidents (FR-INV)
| ID | Requirement | Pri |
|---|---|---|
| FR-INV-01 | From an alert, view surrounding events (same IP/user/host, before and after) as a timeline | P1 |
| FR-INV-02 | Create incident from one or more alerts; statuses and resolution summary | P1 |
| FR-INV-03 | Investigation notes with author and timestamp | P1 |
| FR-INV-04 | Evidence references to events/alerts | P1 |
| FR-INV-05 | Explained correlation (shared IP/user within window); never auto-declares incidents | P1 |

## 9. Reporting (FR-RPT)
| ID | Requirement | Pri |
|---|---|---|
| FR-RPT-01 | CSV export of filtered events and alerts, reflecting stored data exactly, with sensitive-field masking | P1 |
| FR-RPT-02 | PDF summary/incident report | P2 |

## 10. Audit (FR-AUD)
| ID | Requirement | Pri |
|---|---|---|
| FR-AUD-01 | Record logins, failed logins, uploads, deletions, alert status changes, role changes, rule changes (who, what, when, from where) | P0 |
| FR-AUD-02 | Audit records are append-only for application users; Admin can view | P0 |

## 11. Data Management (FR-DATA)
| ID | Requirement | Pri |
|---|---|---|
| FR-DATA-01 | Admin can delete an uploaded log and its derived events/alerts | P1 |
| FR-DATA-02 | Configurable retention period | P2 |
